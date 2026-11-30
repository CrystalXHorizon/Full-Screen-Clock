"""Cancelable online lookup with NetEase as the preferred lyric source."""
import json
from urllib.parse import urlencode

from PySide6.QtCore import QObject, QUrl, Signal
from PySide6.QtNetwork import QNetworkAccessManager, QNetworkReply, QNetworkRequest

from lyrics_core import artist_names, match_track, normalize, parse_lrc


NETEASE = 'https://music.163.com'
LRCLIB = 'https://lrclib.net'


def netease_candidates(payload):
    for song in (payload.get('result') or {}).get('songs') or []:
        artists = {normalize(artist['name']) for artist in song.get('artists', [])}
        yield song['id'], song['name'], artists, (song.get('album') or {}).get('name', ''), song['duration'] / 1000


class LyricsLookup(QObject):
    completed = Signal(object, str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.manager = QNetworkAccessManager(self)
        self.reply = None

    def cancel(self):
        if self.reply:
            reply, self.reply = self.reply, None
            reply.abort()

    def request(self, host, path, params, callback):
        request = QNetworkRequest(QUrl(f'{host}{path}?{urlencode(params)}'))
        request.setRawHeader(b'User-Agent', b'Moment/2.2.3 (https://github.com/CrystalXHorizon/Full-Screen-Clock)')
        if host == NETEASE:
            request.setRawHeader(b'Referer', b'https://music.163.com/')
        request.setTransferTimeout(5500)
        reply = self.manager.get(request)
        self.reply = reply

        def finished():
            reply.deleteLater()
            if reply is not self.reply:
                return
            self.reply = None
            payload = None
            if reply.error() == QNetworkReply.NetworkError.NoError:
                try:
                    payload = json.loads(bytes(reply.readAll()))
                except (ValueError, UnicodeError):
                    pass
            callback(payload)

        reply.finished.connect(finished)
        reply.downloadProgress.connect(lambda size, total: reply.abort() if max(size, total) > 1024 * 1024 else None)

    def lookup(self, track, duration):
        self.cancel()
        if track.netease_id:
            self.netease(track, duration, track.netease_id)
        elif track.artist:
            params = {'s': f'{track.title} {track.artist}', 'type': 1, 'limit': 15}
            self.request(NETEASE, '/api/search/get/web', params,
                         lambda data: self.netease_search(track, duration, data))
        else:
            self.completed.emit(None, 'missing')

    def netease_search(self, track, duration, data):
        try:
            song_id = match_track(track, duration, netease_candidates(data or {}))
        except (AttributeError, KeyError, TypeError, ValueError):
            song_id = None
        if song_id:
            self.netease(track, duration, song_id)
        else:
            self.lrclib(track, duration, data is None)

    def netease(self, track, duration, song_id):
        def received(data):
            if isinstance(data, dict):
                original = data.get('lrc')
                translation = data.get('tlyric')
                lyrics = parse_lrc(original.get('lyric') if isinstance(original, dict) else '',
                                   translation.get('lyric') if isinstance(translation, dict) else '')
                if lyrics.times:
                    self.completed.emit(lyrics, 'netease')
                    return
            self.lrclib(track, duration, data is None)

        self.request(NETEASE, '/api/song/lyric', {'id': song_id, 'lv': -1, 'tv': -1}, received)

    def lrclib(self, track, duration, netease_offline):
        if not track.artist:
            self.completed.emit(None, 'offline' if netease_offline else 'missing')
            return

        def received(data):
            records = {i: item for i, item in enumerate(data) if isinstance(item, dict) and item.get('syncedLyrics')} if isinstance(data, list) else {}
            candidates = ((i, item.get('trackName') or '', artist_names(item.get('artistName') or ''),
                           item.get('albumName') or '', item.get('duration') or 0) for i, item in records.items())
            try:
                index = match_track(track, duration, candidates)
            except (AttributeError, TypeError, ValueError):
                index = None
            lyrics = parse_lrc(records[index]['syncedLyrics']) if index is not None else None
            self.completed.emit(lyrics if lyrics and lyrics.times else None,
                                'lrclib' if lyrics and lyrics.times else ('offline' if data is None else 'missing'))

        self.request(LRCLIB, '/api/search', {'track_name': track.title, 'artist_name': track.artist}, received)
