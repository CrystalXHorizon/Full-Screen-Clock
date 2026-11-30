"""The clock's inline lyrics panel and its Windows media session."""
from collections import OrderedDict
from pathlib import Path
import time

from PySide6.QtCore import Qt, QTime, QTimer
from PySide6.QtWidgets import (QDialog, QFileDialog, QFrame, QSizePolicy, QTimeEdit,
                               QVBoxLayout)

from lyrics_core import PlaybackClock, parse_lrc
from lyrics_online import LyricsLookup
from qt_widgets import Modal, button, label, row
from windows_media import WindowsMedia, is_netease


class LyricsPanel(QFrame):
    def __init__(self, owner, parent):
        super().__init__(parent)
        self.owner = owner
        self.clock = PlaybackClock()
        self.track = None
        self.monitor = None
        self.lookup = LyricsLookup(self)
        self.lookup.completed.connect(self.lyrics_ready)
        self.cache = OrderedDict()
        self.timed = None
        self.result = ''
        self.error = ''
        self.media_error = False

        self.setObjectName('card')
        self.setMaximumWidth(680)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        body = QVBoxLayout(self)
        body.setContentsMargins(16, 8, 12, 8)
        body.setSpacing(0)
        self.song = label('', 'muted')
        self.song.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        self.collapse_btn = button(glyph='close', callback=owner.toggle_lyrics, role='ghost')
        self.collapse_btn.setFixedSize(28, 26)
        header = row(self.song, self.collapse_btn)
        header.setStretch(0, 1)
        body.addLayout(header)

        self.current = label('')
        self.current.setStyleSheet('font-size: 20px; font-weight: 600; color: #f0f2f8;')
        self.current.setWordWrap(True)
        self.current.setFixedHeight(51)
        self.following = label('', 'muted')
        self.following.setStyleSheet('font-size: 13px; color: #abb4c6;')
        self.following.setFixedHeight(20)
        for widget in (self.song, self.current, self.following):
            widget.setTextFormat(Qt.TextFormat.PlainText)
        for widget in (self.current, self.following):
            widget.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Fixed)
            widget.setAlignment(Qt.AlignmentFlag.AlignCenter)
            body.addWidget(widget)
        self.status = label('', 'muted')
        self.status.setTextFormat(Qt.TextFormat.PlainText)
        self.status.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        self.align_btn = button(callback=self.align, role='ghost')
        self.local_btn = button('LRC', self.import_lrc, 'ghost')
        self.online_btn = button(callback=self.set_online, role='ghost')
        self.online_btn.setCheckable(True)
        self.online_btn.setChecked(owner.preferences.lyrics_online)
        for control in (self.align_btn, self.local_btn, self.online_btn):
            control.setStyleSheet('QPushButton { padding: 4px 8px; } QPushButton:checked { background: #303a4d; color: #e0e9fc; }')
        controls = row(self.status, self.align_btn, self.local_btn, self.online_btn)
        controls.setStretch(0, 1)
        body.addLayout(controls)
        self.timer = QTimer(self)
        self.timer.setInterval(100)
        self.timer.timeout.connect(self.tick)
        self.retranslate()

    def retranslate(self):
        tr = self.owner.tr
        self.align_btn.setText(tr('校准', 'Align'))
        self.online_btn.setText(tr('在线匹配', 'Online'))
        for control, tip in (
            (self.collapse_btn, tr('收起歌词', 'Collapse lyrics')),
            (self.local_btn, tr('导入当前歌曲的本地 LRC', 'Import a local LRC for this track')),
            (self.online_btn, tr('用曲目名及歌手向网易云和 LRCLIB 查找歌词。',
                                 'Look up lyrics by track and artist from NetEase and LRCLIB.')),
        ):
            control.setToolTip(tip)
            control.setAccessibleName(tip)
        self.render()

    def start(self):
        if self.monitor is None:
            self.monitor = WindowsMedia()
            self.timer.start()

    def stop(self):
        self.timer.stop()
        if self.monitor:
            self.monitor.stop()
            self.monitor = None
        self.lookup.cancel()
        self.receive(None)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.render()

    def tick(self):
        if self.monitor and self.monitor.updates:
            self.receive(self.monitor.updates.pop())
        self.render()

    def receive(self, sample):
        self.media_error = sample == 'unavailable'
        if self.media_error:
            sample = None
        track = sample.track if sample else None
        if sample:
            self.clock.update(sample)
        else:
            self.clock = PlaybackClock()
        if track != self.track:
            self.track = track
            self.timed = None
            self.result = self.error = ''
            self.lookup.cancel()
            if track in self.cache and (self.online_btn.isChecked() or self.cache[track][1] == 'local'):
                self.timed, self.result = self.cache[track]
            elif track and self.online_btn.isChecked():
                self.start_lookup()
        self.render()

    def set_online(self, enabled):
        self.owner.change('lyrics_online', enabled)
        if not enabled and self.result != 'local':
            self.lookup.cancel()
            self.timed = None
            self.result = ''
        elif enabled and self.track and not self.timed:
            if self.track in self.cache:
                self.timed, self.result = self.cache[self.track]
            else:
                self.start_lookup()
        self.render()

    def start_lookup(self):
        self.result = 'searching'
        self.lookup.lookup(self.track, self.clock.sample.duration)

    def lyrics_ready(self, timed, source):
        self.timed = timed
        self.result = source
        if timed and self.track:
            self.cache[self.track] = (timed, source)
            self.cache.move_to_end(self.track)
            if len(self.cache) > 32:
                self.cache.popitem(last=False)
        self.render()

    def import_lrc(self):
        track = self.track
        name, _ = QFileDialog.getOpenFileName(self, self.owner.tr('选择歌词', 'Choose lyrics'), '', 'LRC (*.lrc)')
        if not name or self.track != track:
            return
        try:
            with Path(name).open('rb') as file:
                data = file.read(512 * 1024 + 1)
            if len(data) > 512 * 1024:
                raise ValueError('LRC too large')
            if data.startswith((b'\xff\xfe', b'\xfe\xff')):
                text = data.decode('utf-16')
            else:
                try:
                    text = data.decode('utf-8-sig')
                except UnicodeDecodeError:
                    text = data.decode('gb18030')
            timed = parse_lrc(text)
            if not timed.times:
                raise ValueError('LRC has no timestamps')
        except (OSError, ValueError):
            self.error = self.owner.tr('无法读取带时间戳的 LRC', 'Could not read a timed LRC')
            self.render()
            return
        self.lookup.cancel()
        self.error = ''
        self.lyrics_ready(timed, 'local')

    def align(self):
        track = self.track
        owner = self.owner
        position = int(self.clock.position(time.monotonic()))
        dialog = Modal(self, owner.tr('校准歌词进度', 'Align lyrics'),
                       owner.tr('输入播放器当前显示的进度，然后应用。', 'Enter the position shown in your player.'))
        edit = QTimeEdit(QTime(0, 0).addSecs(position % 86400))
        edit.setDisplayFormat('HH:mm:ss')
        edit.setAccessibleName(owner.tr('播放器当前进度', 'Current playback position'))
        dialog.body.addWidget(edit)
        dialog.body.addLayout(row(None, button(owner.tr('取消', 'Cancel'), dialog.reject, 'ghost'),
                                  button(owner.tr('应用', 'Apply'), dialog.accept, 'primary')))
        if dialog.exec() == QDialog.DialogCode.Accepted and self.track == track:
            self.clock.align(QTime(0, 0).secsTo(edit.time()), time.monotonic())
            self.render()

    def render(self):
        tr = self.owner.tr
        track, sample = self.track, self.clock.sample
        estimate = sample is not None and sample.position is None
        self.align_btn.setVisible(estimate)
        self.local_btn.setEnabled(track is not None)
        self.song.setText(self.song.fontMetrics().elidedText(
            ' · '.join(filter(None, (track.title, track.artist))) if track else tr('歌词', 'Lyrics'),
            Qt.TextElideMode.ElideRight, max(0, self.width() - 68)))
        position = self.clock.position(time.monotonic())
        footer = self.error
        secondary = ''
        if self.timed and track:
            current, secondary = self.timed.at(round(position * 1000))
            if not current:
                current = '♪'
        elif track:
            current = tr('正在匹配歌词…', 'Looking up lyrics…') if self.result == 'searching' else track.title
            hints = {
                'missing': tr('没有匹配的同步歌词，可导入 LRC', 'No matching synced lyrics. Import an LRC file.'),
                'offline': tr('歌词服务未连接，仍可导入 LRC', 'Lyrics service unavailable. Import an LRC file.'),
            }
            secondary = hints.get(self.result, tr('开启在线匹配，或导入 LRC', 'Enable online lookup or import an LRC file.') if not self.result else '')
        else:
            current = tr('等待播放', 'Waiting for playback')
            secondary = tr('请在网易云或支持 SMTC 的播放器中播放歌曲', 'Play a song in NetEase or an SMTC-compatible player')
            if self.media_error:
                secondary = tr('暂时无法读取 Windows 媒体会话', 'Windows media sessions are unavailable')
        if track and not footer:
            seconds = int(position)
            flags = [f'{seconds//60:02}:{seconds%60:02}', tr('估算', 'Estimated') if estimate else 'SMTC']
            if sample and not sample.playing:
                flags.append(tr('已暂停', 'Paused'))
            if self.result in ('netease', 'lrclib', 'local'):
                flags.append({'netease': tr('网易云', 'NetEase'), 'lrclib': 'LRCLIB', 'local': 'LRC'}[self.result])
            footer = ' · '.join(flags)
        if track and estimate and is_netease(track.source):
            self.status.setToolTip(tr('网易云未上报真实进度。拖动后请校准，InfLink-rs 可补全时间轴。',
                                      'NetEase has no timeline. Align after seeking, or add an InfLink-rs timeline.'))
        else:
            self.status.setToolTip('')
        self.current.setText(current)
        self.following.setText(self.following.fontMetrics().elidedText(
            secondary, Qt.TextElideMode.ElideRight, max(0, self.width() - 32)))
        self.status.setText(footer)
