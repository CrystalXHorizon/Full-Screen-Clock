"""Timed lyrics, playback position and track matching without GUI dependencies."""
from bisect import bisect_right
from dataclasses import dataclass, field
import re
import unicodedata


@dataclass(frozen=True)
class Track:
    source: str
    title: str
    artist: str
    album: str = ''
    netease_id: str = ''


@dataclass(frozen=True)
class Playback:
    track: Track
    sampled_at: float
    playing: bool
    duration: float = 0
    position: float | None = None
    timeline_stamp: float = 0
    timeline_age: float = 0
    rate: float = 1


class PlaybackClock:
    def __init__(self):
        self.sample = None
        self.anchor = 0.0

    def update(self, sample):
        previous = self.sample
        same_track = previous is not None and sample.track == previous.track
        if sample.position is None:
            self.anchor = self.position(sample.sampled_at) if same_track else 0.0
        elif not same_track or (sample.position, sample.timeline_stamp) != (previous.position, previous.timeline_stamp):
            self.anchor = sample.position + sample.timeline_age * sample.rate * sample.playing
        else:
            # Clients may publish a playback state change before updating the timeline.
            self.anchor = self.position(sample.sampled_at)
        self.sample = sample

    def position(self, now):
        sample = self.sample
        if sample is None:
            return 0.0
        position = self.anchor + max(0, now - sample.sampled_at) * sample.rate * sample.playing
        return max(0, min(position, sample.duration)) if sample.duration > 0 else max(0, position)

    def align(self, position, now):
        if self.sample and self.sample.position is None:
            running_time = max(0, now - self.sample.sampled_at) * self.sample.rate * self.sample.playing
            self.anchor = position - running_time


STAMP = re.compile(r'\[(\d{1,5}):([0-5]\d)(?:[.:](\d{1,3}))?\]')
OFFSET = re.compile(r'^\[offset:\s*([+-]?\d{1,7})\s*\]$', re.IGNORECASE | re.MULTILINE)


@dataclass(frozen=True)
class TimedLyrics:
    times: tuple[int, ...]
    lines: tuple[str, ...]
    translation: dict[int, str] = field(default_factory=dict)

    def at(self, milliseconds):
        index = bisect_right(self.times, milliseconds) - 1
        current = self.lines[index] if index >= 0 else ''
        subtitle = self.translation.get(self.times[index], '') if index >= 0 else ''
        if not subtitle and index + 1 < len(self.lines):
            subtitle = self.lines[index + 1]
        return current, subtitle


def parse_lrc(text, translated=''):
    def read(raw):
        lines = {}
        if not isinstance(raw, str):
            return lines
        offset = OFFSET.search(raw.replace('\r', ''))
        shift = int(offset[1]) if offset else 0
        for line in raw.splitlines():
            end = 0
            times = []
            while stamp := STAMP.match(line, end):
                end = stamp.end()
                minutes, seconds, fraction = stamp.groups()
                milliseconds = (int(minutes) * 60 + int(seconds)) * 1000 + int((fraction or '').ljust(3, '0'))
                times.append(milliseconds - shift)
            # An empty timed line intentionally clears the current lyric.
            lyric = line[end:].strip()
            for timestamp in times:
                lines[timestamp] = lyric
        return lines

    lines = read(text)
    times = tuple(sorted(lines))
    return TimedLyrics(times, tuple(lines[t] for t in times), read(translated))


def normalize(value):
    return ''.join(c for c in unicodedata.normalize('NFKC', value).casefold() if c.isalnum())


def artist_names(value):
    return {name for part in re.split(r'\s+(?:&|feat\.?|ft\.?)\s+|[/、;,，]', value, flags=re.I)
            if (name := normalize(part))}


def match_track(track, duration, candidates):
    """Prefer exact title and artist, then disambiguate by album and length."""
    title, artist, album = normalize(track.title), artist_names(track.artist), normalize(track.album)
    if not title or not artist:
        return None
    ranked = []
    for key, name, performers, record, length in candidates:
        if not artist.intersection(performers) or title != normalize(name):
            continue
        error = abs(length - duration) if length and duration else 0
        if error > 5 and length and duration:
            continue
        ranked.append(((album != normalize(record) if album else False, error, artist != performers), key, length))
    ranked.sort(key=lambda item: item[0])
    if not ranked:
        return None
    score, key, length = ranked[0]
    for other_score, other_key, other_length in ranked[1:]:
        if other_score != score:
            break
        if other_key != key and (not length or not other_length or abs(length - other_length) > 2):
            return None
    return key
