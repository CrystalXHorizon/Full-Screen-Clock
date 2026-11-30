"""Clock state and validated, atomic preferences; independent of the UI toolkit."""
from dataclasses import asdict, dataclass
from pathlib import Path
import json
import math
import os
import re
import time


MAX_SECONDS = 99 * 3600 + 59 * 60 + 59


def format_time(seconds: int) -> str:
    seconds = max(0, min(MAX_SECONDS, int(seconds)))
    hours, remainder = divmod(seconds, 3600)
    minutes, seconds = divmod(remainder, 60)
    return f'{hours:02}:{minutes:02}:{seconds:02}'


@dataclass
class Preferences:
    lang: str = 'zh'
    custom_text: str = '专注此刻'
    text_color: str = '#F5F5F7'
    desc_color: str = '#989BA4'
    bg_color: str = '#111215'
    bg_path: str = ''
    time_font_family: str = 'Segoe UI Light'
    text_font_family: str = 'Microsoft YaHei UI'
    time_font_size: int = 148
    text_font_size: int = 18
    bg_scale_percent: int = 100
    dim_percent: int = 45
    time_bold: bool = False
    text_bold: bool = False
    time_shadow: bool = False
    show_seconds: bool = True
    show_date: bool = True
    sound: bool = True
    always_on_top: bool = False
    lyrics_online: bool = False
    pomodoro_work: int = 25
    pomodoro_short: int = 5
    pomodoro_long: int = 15
    pomodoro_rounds: int = 4

    @classmethod
    def from_dict(cls, raw):
        result = cls()
        if not isinstance(raw, dict):
            return result
        limits = {'time_font_size': (48, 240), 'text_font_size': (12, 48),
                  'bg_scale_percent': (100, 300), 'dim_percent': (0, 90),
                  'pomodoro_work': (1, 180), 'pomodoro_short': (1, 60),
                  'pomodoro_long': (1, 120), 'pomodoro_rounds': (2, 12)}
        for key, default in asdict(result).items():
            value = raw.get(key)
            if key in limits and type(value) is int:
                low, high = limits[key]
                setattr(result, key, max(low, min(high, value)))
            elif type(default) is bool and type(value) is bool:
                setattr(result, key, value)
            elif key.endswith('_color'):
                if isinstance(value, str) and re.fullmatch(r'#[a-fA-F0-9]{6}', value):
                    setattr(result, key, value.upper())
            elif key == 'lang':
                if value in ('zh', 'en'):
                    result.lang = value
            elif isinstance(value, str):
                setattr(result, key, value[:4000] if key == 'custom_text' else value[:1024])
        return result


class PreferenceStore:
    def __init__(self, path: Path, legacy: Path | None = None, preview=False):
        self.path, self.legacy, self.preview = path, legacy, preview
        self.error = ''

    def load(self):
        if self.preview:
            return Preferences()
        source = self.path if self.path.exists() else self.legacy
        if source and source.exists():
            try:
                return Preferences.from_dict(json.loads(source.read_text(encoding='utf-8-sig')))
            except (OSError, ValueError) as error:
                self.error = str(error)
        return Preferences()

    def save(self, preferences):
        if self.preview:
            return
        self.path.parent.mkdir(parents=True, exist_ok=True)
        temporary = self.path.with_suffix('.tmp')
        temporary.write_text(json.dumps(asdict(preferences), ensure_ascii=False, indent=2), encoding='utf-8')
        os.replace(temporary, self.path)


class TimerModel:
    def __init__(self, monotonic=time.monotonic, wall=time.time):
        self.monotonic, self.wall = monotonic, wall
        self.mode = 'clock'
        self.duration = 25 * 60
        self.countdown_duration = self.duration
        self.elapsed_before = 0.0
        self.started_at = None
        self.clock_offset = 0
        self.finished = False
        self.pomodoro_plan = (25, 5, 15, 4)
        self.phase = 'work'
        self.completed = 0

    @property
    def running(self):
        return self.started_at is not None

    def elapsed(self):
        return self.elapsed_before + (self.monotonic() - self.started_at if self.running else 0)

    def set_mode(self, mode):
        if mode not in ('clock', 'countup', 'countdown', 'pomodoro'):
            raise ValueError('Unknown timer mode')
        if mode != self.mode:
            if self.mode == 'countdown':
                self.countdown_duration = self.duration
            if self.mode == 'pomodoro':
                self.duration = self.countdown_duration
            self.mode = mode
            self.reset()
            if mode == 'pomodoro':
                self.reset_pomodoro()

    def configure_pomodoro(self, work, short, long, rounds):
        values = (work, short, long, rounds)
        if any(type(v) is not int or not low <= v <= high
               for v, (low, high) in zip(values, ((1, 180), (1, 60), (1, 120), (2, 12)))):
            raise ValueError('Invalid pomodoro plan')
        self.pomodoro_plan = values
        self.reset_pomodoro()

    def reset_pomodoro(self):
        self.reset()
        self.phase, self.completed = 'work', 0
        self.duration = self.pomodoro_plan[0] * 60

    def next_phase(self):
        self.phase = ('long' if self.completed % self.pomodoro_plan[3] == 0 else 'short') if self.phase == 'work' else 'work'
        self.reset()
        self.duration = self.pomodoro_plan[('work', 'short', 'long').index(self.phase)] * 60

    def reset(self):
        self.elapsed_before = 0.0
        self.started_at = None
        self.finished = False

    def toggle(self):
        if self.mode == 'clock':
            return
        if self.finished:
            self.next_phase() if self.mode == 'pomodoro' else self.reset()
        if self.running:
            self.elapsed_before = self.elapsed()
            self.started_at = None
        else:
            self.started_at = self.monotonic()

    def set_seconds(self, seconds):
        if not 0 <= seconds <= MAX_SECONDS:
            raise ValueError('Time out of range')
        if self.mode == 'clock':
            if seconds >= 24 * 3600:
                raise ValueError('Clock hours must be below 24')
            now = time.localtime(self.wall())
            self.clock_offset = seconds - (now.tm_hour * 3600 + now.tm_min * 60 + now.tm_sec)
        elif self.mode == 'countdown':
            if seconds == 0:
                raise ValueError('Countdown must be greater than zero')
            self.reset()
            self.duration = seconds
        else:
            self.reset()
            self.elapsed_before = seconds

    def tick(self):
        """Return True once on reaching zero, suitable for one completion notification."""
        if self.mode in ('countdown', 'pomodoro') and self.running and self.elapsed() >= self.duration:
            self.elapsed_before = float(self.duration)
            self.started_at = None
            self.finished = True
            if self.mode == 'pomodoro' and self.phase == 'work':
                self.completed += 1
            return True
        return False

    def display(self, seconds=True):
        if self.mode == 'clock':
            return time.strftime('%H:%M:%S' if seconds else '%H:%M', time.localtime(self.wall() + self.clock_offset))
        value = max(0, math.ceil(self.duration - self.elapsed())) if self.mode in ('countdown', 'pomodoro') else int(self.elapsed())
        return format_time(value)

    def progress(self):
        return min(1.0, self.elapsed() / self.duration) if self.mode in ('countdown', 'pomodoro') else 0
