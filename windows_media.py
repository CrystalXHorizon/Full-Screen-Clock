"""Read Microsoft's global SMTC session without controlling the player."""
import asyncio
from collections import deque
from datetime import datetime, timezone
import re
import threading
import time

from lyrics_core import Playback, Track


def is_netease(source):
    source = source.casefold()
    return 'cloudmusic' in source or 'inflink' in source or 'netease' in source


class WindowsMedia:
    def __init__(self):
        self.updates = deque(maxlen=1)
        self.stopped = threading.Event()
        self.thread = threading.Thread(target=self.run, daemon=True, name='GSMTC')
        self.thread.start()

    def stop(self):
        self.stopped.set()

    def run(self):
        try:
            from winrt.runtime import ApartmentType, init_apartment, uninit_apartment
            init_apartment(ApartmentType.MULTI_THREADED)
            try:
                asyncio.run(self.poll())
            finally:
                uninit_apartment()
        except (OSError, ImportError, RuntimeError):
            self.updates.append('unavailable')

    async def poll(self):
        from winrt.windows.foundation import collections  # Register WinRT vector types.
        from winrt.windows.media.control import (
            GlobalSystemMediaTransportControlsSessionManager as Manager,
            GlobalSystemMediaTransportControlsSessionPlaybackStatus as Status,
        )

        manager = None
        while not self.stopped.is_set():
            try:
                if manager is None:
                    manager = await asyncio.wait_for(Manager.request_async(), timeout=3)
                current = manager.get_current_session()
                sessions = manager.get_sessions() or ()
                available = []
                for session in sessions:
                    info = session.get_playback_info()
                    if info and info.playback_status in (Status.PLAYING, Status.PAUSED):
                        priority = (info.playback_status == Status.PLAYING,
                                    is_netease(session.source_app_user_model_id), session == current)
                        available.append((priority, session, info))
                snapshot = None
                for _, session, info in sorted(available, key=lambda item: item[0], reverse=True):
                    props = await asyncio.wait_for(session.try_get_media_properties_async(), timeout=2)
                    if props and props.title.strip():
                        timeline = session.get_timeline_properties()
                        snapshot = make_snapshot(session.source_app_user_model_id, props, timeline,
                                                 info.playback_status == Status.PLAYING, info.playback_rate)
                        break
                self.updates.append(snapshot)
            except (OSError, RuntimeError, TimeoutError):
                manager = None
                self.updates.append('unavailable')
                if self.stopped.wait(1.5):
                    break
            self.stopped.wait(0.35)


def make_snapshot(source, props, timeline, playing, rate):
    song = ''
    if is_netease(source):
        for genre in props.genres or ():
            if match := re.fullmatch(r'NCM-(\d{1,20})', genre, re.IGNORECASE):
                song = match[1]
                break
    track = Track(source, props.title.strip(), (props.artist or props.album_artist).strip(),
                  props.album_title.strip(), song)
    now = time.monotonic()
    rate = rate if rate and 0 < rate <= 8 else 1
    if timeline is None:
        return Playback(track, now, playing, rate=rate)
    start = timeline.start_time.total_seconds()
    position = timeline.position.total_seconds() - start
    duration = max(0, timeline.end_time.total_seconds() - start)
    updated = timeline.last_updated_time
    if updated.year < 2000:
        if not (position > 0 or duration > 0):
            return Playback(track, now, playing, rate=rate)
        return Playback(track, now, playing, duration, position, rate=rate)
    age = max(0, (datetime.now(timezone.utc) - updated).total_seconds())
    # A stale timeline must not extrapolate days into the current track.
    if age > (duration or 3600):
        age = 0
    return Playback(track, now, playing, duration, position, updated.timestamp(), age, rate)
