"""Moment: a high-DPI Qt clock with one visual language throughout."""
from pathlib import Path
import sys
import time
from PySide6.QtCore import QEvent, Qt, QRectF, QPointF, QTimer
from PySide6.QtGui import (QColor, QFont, QFontMetricsF, QLinearGradient, QPainter, QPainterPath, QPen,
    QRadialGradient, QImage, QImageReader, QShortcut, QKeySequence, QIcon)
from PySide6.QtWidgets import (QApplication, QMainWindow, QWidget, QFrame, QLabel,
    QVBoxLayout, QHBoxLayout, QScrollArea, QStackedWidget, QComboBox, QPlainTextEdit,
    QFileDialog, QDialog, QSizeGrip, QSizePolicy, QLineEdit, QAbstractSpinBox)
from clock_core import Preferences, PreferenceStore, TimerModel
from lyrics_panel import LyricsPanel
from qt_modes import PomodoroDialog, FloatingClock
from qt_widgets import STYLE, icon, label, button, row, Segmented, Switch, SliderField, Modal, TimeDialog, ColorDialog

APP_VERSION = '2.2.3'


class WindowBackdrop(QFrame):
    def __init__(self, owner):
        super().__init__()
        self.owner = owner
        self.image, self.image_path = QImage(), ''

    def load_background(self):
        path = self.owner.preferences.bg_path
        if path == self.image_path:
            return
        if not path:
            self.image, self.image_path = QImage(), ''
            self.update()
            return
        reader = QImageReader(path)
        reader.setAutoTransform(True)
        size = reader.size()
        if max(size.width(), size.height()) > 4096:
            size.scale(4096, 4096, Qt.AspectRatioMode.KeepAspectRatio)
            reader.setScaledSize(size)
        image = reader.read()
        if image.isNull():
            raise ValueError(reader.errorString())
        self.image, self.image_path = image, path
        self.update()

    def paint_photo(self, painter):
        prefs = self.owner.preferences
        bounds = QRectF(self.rect())
        scale = max(bounds.width()/self.image.width(), bounds.height()/self.image.height())
        scale *= max(100, prefs.bg_scale_percent) / 100
        width, height = self.image.width()*scale, self.image.height()*scale
        target = QRectF((bounds.width()-width)/2, (bounds.height()-height)/2, width, height)

        painter.fillRect(bounds, QColor(prefs.bg_color))
        painter.drawImage(target, self.image)
        painter.fillRect(bounds, QColor(0, 0, 0, round(255*prefs.dim_percent/100)))

        # Keep the window controls legible over bright photos.
        if not self.owner.focus_mode:
            shade = QLinearGradient(0, 0, 0, bounds.height())
            fade = min(0.45, 140/max(1, bounds.height()))
            shade.setColorAt(0, QColor(0, 0, 0, 170))
            shade.setColorAt(fade, QColor(0, 0, 0, 0))
            shade.setColorAt(1-fade, QColor(0, 0, 0, 0))
            shade.setColorAt(1, QColor(0, 0, 0, 170))
            painter.fillRect(bounds, shade)

    def paintEvent(self, event):
        if self.image.isNull():
            super().paintEvent(event)
            return

        painter = QPainter(self)
        painter.setRenderHints(QPainter.RenderHint.Antialiasing | QPainter.RenderHint.SmoothPixmapTransform)
        rounded = not self.property('edgeToEdge')
        bounds = QRectF(self.rect())
        if rounded:
            clip = QPainterPath()
            clip.addRoundedRect(bounds, 16, 16)
            painter.setClipPath(clip)
        self.paint_photo(painter)
        if rounded:
            painter.setPen(QColor(255, 255, 255, 45))
            painter.drawRoundedRect(bounds.adjusted(.5, .5, -.5, -.5), 16, 16)
        painter.end()


class ClockFace(QWidget):
    def __init__(self, owner):
        super().__init__()
        self.owner = owner
        self.setMinimumSize(360, 280)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHints(QPainter.RenderHint.Antialiasing | QPainter.RenderHint.TextAntialiasing)
        prefs, model = self.owner.preferences, self.owner.model
        width, height = self.width(), self.height()
        if self.owner.shell.image.isNull():
            p.fillRect(self.rect(), QColor(prefs.bg_color))
            glow = QRadialGradient(QPointF(width*.5, height*.35), width*.65)
            glow.setColorAt(0, QColor(255, 255, 255, 8))
            glow.setColorAt(1, QColor(255, 255, 255, 0))
            p.fillRect(self.rect(), glow)
        sections = model.display(prefs.show_seconds).split(':')
        main, seconds = ':'.join(sections[:2]), ':'+sections[2] if len(sections) == 3 else ''
        font = QFont(prefs.time_font_family)
        font.setWeight(QFont.Weight.DemiBold if prefs.time_bold else QFont.Weight.Light)
        size = min(prefs.time_font_size, height*.29)
        font.setPixelSize(max(24, int(size)))
        small = QFont(font)
        small.setPixelSize(max(16, int(size*.36)))
        def total_width():
            return QFontMetricsF(font).horizontalAdvance(main) + (QFontMetricsF(small).horizontalAdvance(seconds)+14 if seconds else 0)
        if total_width() > width-72:
            ratio = (width-72)/total_width()
            font.setPixelSize(max(24, int(font.pixelSize()*ratio)))
            small.setPixelSize(max(16, int(small.pixelSize()*ratio)))
        metrics = QFontMetricsF(font)
        baseline = height*.47 + metrics.capHeight()*.40
        compact = height < 280
        left = (width-total_width())/2
        if model.mode != 'clock' or prefs.show_date:
            title = self.owner.date_text() if model.mode == 'clock' else self.owner.mode_caption()
            p.setFont(QFont('Microsoft YaHei UI', 10))
            p.setPen(QColor(prefs.desc_color))
            title_gap = 36 if compact else 64
            p.drawText(QRectF(20, baseline-metrics.capHeight()-title_gap, width-40, 30), Qt.AlignmentFlag.AlignCenter, title)
        if prefs.time_shadow:
            p.setFont(font)
            p.setPen(QColor(0, 0, 0, 150))
            p.drawText(QPointF(left+2, baseline+3), main)
        p.setFont(font)
        p.setPen(QColor(prefs.text_color))
        p.drawText(QPointF(left, baseline), main)
        if seconds:
            p.setFont(small)
            p.setPen(QColor(prefs.desc_color))
            p.drawText(QPointF(left+metrics.horizontalAdvance(main)+14, baseline-4), seconds)
        desc = QFont(prefs.text_font_family)
        desc.setPixelSize(prefs.text_font_size)
        desc.setBold(prefs.text_bold)
        p.setFont(desc)
        p.setPen(QColor(prefs.desc_color))
        note_top = baseline + (20 if compact else 40)
        note_height = max(0, height - note_top - (28 if compact else 40))
        p.drawText(QRectF(36, note_top, width-72, note_height),
                   Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignTop | Qt.TextFlag.TextWordWrap, prefs.custom_text)
        if model.mode in ('countdown', 'pomodoro'):
            p.setPen(QPen(QColor('#363b45'), 3, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
            p.drawLine(QPointF(width/2-80, height-20), QPointF(width/2+80, height-20))
            p.setPen(QPen(QColor('#b7c9e8'), 3, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
            p.drawLine(QPointF(width/2-80, height-20), QPointF(width/2-80+160*model.progress(), height-20))
        p.end()


class TitleBar(QFrame):
    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton and self.window().windowHandle():
            self.window().windowHandle().startSystemMove()

    def mouseDoubleClickEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.window().toggle_maximize()


class Inspector(QFrame):
    def __init__(self, owner):
        super().__init__()
        self.owner = owner
        self.setObjectName('inspector')
        self.setFixedWidth(348)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(22, 24, 22, 16)
        layout.setSpacing(18)
        close = button(glyph='close', role='ghost', callback=owner.toggle_inspector, tip=owner.tr('关闭面板', 'Close panel'))
        close.setFixedSize(30, 30)
        layout.addLayout(row(label(owner.tr('个性化', 'Personalize'), 'title'), None, close))
        layout.addWidget(label(owner.tr('即时预览，每一处都合你心意。', 'Make this moment your own.'), 'muted'))
        self.tabs = Segmented([owner.tr('外观', 'Look'), owner.tr('背景', 'Scene'), owner.tr('文字', 'Text'), owner.tr('设置', 'More')])
        for tab in self.tabs.buttons:
            tab.setStyleSheet('padding: 8px 10px;')
        layout.addWidget(self.tabs)
        self.pages = QStackedWidget()
        layout.addWidget(self.pages, 1)
        self.tabs.selected.connect(self.pages.setCurrentIndex)
        for page in (self.appearance(), self.background(), self.text_page(), self.settings()):
            self.pages.addWidget(page)
        layout.addWidget(label(owner.tr('所有更改自动保存', 'Changes save automatically') if not owner.store.preview
                               else owner.tr('预览模式 · 不覆盖已有设置', 'Preview · settings stay untouched'), 'muted'))

    def page(self):
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        content = QWidget()
        content.setStyleSheet('background: transparent;')
        layout = QVBoxLayout(content)
        layout.setContentsMargins(0, 0, 7, 0)
        layout.setSpacing(16)
        scroll.setWidget(content)
        return scroll, layout

    def card(self, layout, title):
        layout.addWidget(label(title, 'section'))
        card = QFrame()
        card.setObjectName('card')
        body = QVBoxLayout(card)
        body.setContentsMargins(15, 14, 15, 14)
        body.setSpacing(12)
        layout.addWidget(card)
        return body

    def switch(self, body, title, key):
        control = Switch(getattr(self.owner.preferences, key))
        control.setAccessibleName(title)
        control.toggled.connect(lambda value: self.owner.change(key, value))
        body.addLayout(row(label(title), None, control))

    def slider(self, body, title, key, low, high, suffix=''):
        field = SliderField(title, low, high, getattr(self.owner.preferences, key), suffix)
        field.changed.connect(lambda value: self.owner.change(key, value))
        body.addWidget(field)

    def fonts(self, body, key):
        select = QComboBox()
        options = ['Segoe UI Light', 'Segoe UI', 'Microsoft YaHei UI', 'Bahnschrift', 'Arial', 'Georgia', 'Consolas']
        current = getattr(self.owner.preferences, key)
        if current not in options:
            options.insert(0, current)
        select.addItems(options)
        select.setCurrentText(current)
        select.setAccessibleName(self.owner.tr('字体', 'Font'))
        select.currentTextChanged.connect(lambda value: self.owner.change(key, value))
        body.addWidget(select)

    def colors(self, body, key, choices):
        buttons = QHBoxLayout()
        buttons.setSpacing(8)
        for color in choices:
            control = button(callback=lambda checked=False, value=color: self.owner.change(key, value), tip=color)
            control.setFixedSize(27, 27)
            control.setStyleSheet(f'QPushButton {{ background: {color}; border: 2px solid #626873; border-radius: 13px; padding: 0; }} QPushButton:hover {{ border-color: white; }}')
            buttons.addWidget(control)
        buttons.addStretch()
        body.addLayout(buttons)
        body.addWidget(button(self.owner.tr('自定义颜色', 'Custom color'), lambda: self.owner.pick_color(key), 'ghost'))

    def appearance(self):
        page, layout = self.page()
        body = self.card(layout, self.owner.tr('时间样式', 'TIME STYLE'))
        self.fonts(body, 'time_font_family')
        self.slider(body, self.owner.tr('数字大小', 'Size'), 'time_font_size', 48, 240)
        self.switch(body, self.owner.tr('加粗数字', 'Bold digits'), 'time_bold')
        self.switch(body, self.owner.tr('柔和投影', 'Soft shadow'), 'time_shadow')
        body = self.card(layout, self.owner.tr('数字颜色', 'DIGIT COLOR'))
        self.colors(body, 'text_color', ['#F5F5F7', '#D3E0F8', '#D5E9DC', '#ECDCC5', '#E3D9F0', '#F1D1D2'])
        body = self.card(layout, self.owner.tr('信息显示', 'INFORMATION'))
        self.switch(body, self.owner.tr('显示秒数', 'Show seconds'), 'show_seconds')
        self.switch(body, self.owner.tr('显示日期', 'Show date'), 'show_date')
        layout.addWidget(button(self.owner.tr('恢复默认外观', 'Reset appearance'), self.owner.reset_appearance, 'ghost'))
        layout.addStretch()
        return page

    def background(self):
        page, layout = self.page()
        body = self.card(layout, self.owner.tr('精选底色', 'CURATED COLORS'))
        for title, color in [(self.owner.tr('曜石', 'Obsidian'), '#111215'),
                             (self.owner.tr('午夜', 'Midnight'), '#131B2B'),
                             (self.owner.tr('松林', 'Pine'), '#17231F'),
                             (self.owner.tr('暖灰', 'Warm stone'), '#262320')]:
            btn = button(f'●   {title}                 {color}', lambda checked=False, c=color: self.owner.set_background_color(c))
            btn.setStyleSheet(f'QPushButton {{ background: {color}; text-align: left; padding: 16px 12px; border-radius: 10px; border: 1px solid #41454c; }} QPushButton:hover {{ border-color: #9ca6b9; }}')
            body.addWidget(btn)
        body.addWidget(button(self.owner.tr('自定义底色', 'Custom background'), lambda: self.owner.pick_color('bg_color'), 'ghost'))
        body = self.card(layout, self.owner.tr('你的照片', 'YOUR PHOTO'))
        self.image_caption = label(Path(self.owner.preferences.bg_path).name or self.owner.tr('选择一张照片作为背景', 'Choose a background photo'), 'muted')
        self.image_caption.setWordWrap(True)
        body.addWidget(self.image_caption)
        body.addWidget(button(self.owner.tr('导入图片', 'Import image'), self.owner.choose_image, glyph='image'))
        body.addWidget(button(self.owner.tr('移除图片', 'Remove image'), self.owner.remove_image, 'ghost'))
        self.slider(body, self.owner.tr('背景缩放', 'Scale'), 'bg_scale_percent', 100, 300, '%')
        self.slider(body, self.owner.tr('暗化背景', 'Dim image'), 'dim_percent', 0, 90, '%')
        layout.addStretch()
        return page

    def text_page(self):
        page, layout = self.page()
        body = self.card(layout, self.owner.tr('一句话，留给此刻', 'A NOTE TO YOURSELF'))
        editor = QPlainTextEdit(self.owner.preferences.custom_text)
        editor.setPlaceholderText(self.owner.tr('写下你想看见的话…', 'A little reminder…'))
        editor.setAccessibleName(self.owner.tr('自定义文字', 'Custom text'))
        editor.setFixedHeight(112)
        editor.textChanged.connect(lambda: self.owner.change('custom_text', editor.toPlainText()[:4000]))
        body.addWidget(editor)
        body.addWidget(label(self.owner.tr('支持换行；留空即可隐藏。', 'Leave blank to hide.'), 'muted'))
        body = self.card(layout, self.owner.tr('文字样式', 'TEXT STYLE'))
        self.fonts(body, 'text_font_family')
        self.slider(body, self.owner.tr('文字大小', 'Size'), 'text_font_size', 12, 48)
        self.switch(body, self.owner.tr('加粗文字', 'Bold text'), 'text_bold')
        self.colors(body, 'desc_color', ['#989BA4', '#D9DCE3', '#AABCD8', '#B4CDBF', '#D8C2A4', '#C8B7D8'])
        layout.addStretch()
        return page

    def settings(self):
        page, layout = self.page()
        body = self.card(layout, self.owner.tr('偏好设置', 'PREFERENCES'))
        self.switch(body, self.owner.tr('窗口始终置顶', 'Always on top'), 'always_on_top')
        self.switch(body, self.owner.tr('倒计时结束提示音', 'Completion sound'), 'sound')
        select = QComboBox()
        select.addItems(['简体中文', 'English'])
        select.setCurrentIndex(1 if self.owner.preferences.lang == 'en' else 0)
        select.currentIndexChanged.connect(lambda index: self.owner.set_language('en' if index else 'zh'))
        body.addWidget(label(self.owner.tr('界面语言', 'Language'), 'muted'))
        body.addWidget(select)
        body = self.card(layout, self.owner.tr('快捷操作', 'SHORTCUTS'))
        for title, key in [(self.owner.tr('暂停 / 继续', 'Pause / resume'), 'Space'),
                           (self.owner.tr('专注模式', 'Focus mode'), 'Ctrl + F'),
                           (self.owner.tr('全屏显示', 'Fullscreen'), 'F11'),
                           (self.owner.tr('个性化面板', 'Personalize'), 'Ctrl + ,'),
                           (self.owner.tr('重置计时', 'Reset timer'), 'Ctrl + R'),
                           (self.owner.tr('返回', 'Back'), 'Esc')]:
            body.addLayout(row(label(title), None, label(key, 'muted')))
        body = self.card(layout, 'MOMENT')
        body.addWidget(label(self.owner.tr('给时间一点留白。', 'A little room for time.')))
        body.addWidget(label('Desktop Clock  /  '+APP_VERSION, 'muted'))
        body.addWidget(button(self.owner.tr('关于与开源许可', 'About & licenses'), self.owner.about, 'ghost'))
        layout.addStretch()
        return page


class ClockWindow(QMainWindow):
    def __init__(self, store):
        super().__init__()
        self.store, self.preferences, self.model = store, store.load(), TimerModel()
        self.model.pomodoro_plan = tuple(getattr(self.preferences, 'pomodoro_'+key) for key in ('work', 'short', 'long', 'rounds'))
        self.floating = None
        self.focus_mode, self.inspector = False, None
        self.resize(1180, 760)
        self.setMinimumSize(840, 580)
        self.setWindowTitle('Moment · 桌面时钟 '+APP_VERSION + (' · Preview' if store.preview else ''))
        self.setWindowIcon(icon('clock', '#bacceb', 64))
        self.setWindowFlags(Qt.WindowType.Window | Qt.WindowType.FramelessWindowHint)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setStyleSheet(STYLE)
        self.save_timer = QTimer(self)
        self.save_timer.setSingleShot(True)
        self.save_timer.setInterval(350)
        self.save_timer.timeout.connect(self.save)
        self.shell = WindowBackdrop(self)
        self.shell.setObjectName('shell')
        self.setCentralWidget(self.shell)
        self.outer = QVBoxLayout(self.shell)
        self.outer.setContentsMargins(1, 1, 1, 1)
        self.outer.setSpacing(0)
        self.build_header()
        self.content = QHBoxLayout()
        self.content.setContentsMargins(0, 0, 0, 0)
        self.content.setSpacing(0)
        self.outer.addLayout(self.content, 1)
        self.stage = QWidget()
        stage = QVBoxLayout(self.stage)
        stage.setContentsMargins(0, 0, 0, 0)
        stage.setSpacing(0)
        self.face = ClockFace(self)
        stage.addWidget(self.face, 1)
        self.lyrics_host = QWidget(self.stage)
        lyrics_layout = QHBoxLayout(self.lyrics_host)
        lyrics_layout.setContentsMargins(24, 0, 24, 12)
        lyrics_layout.setSpacing(0)
        self.lyrics = LyricsPanel(self, self.lyrics_host)
        lyrics_layout.addStretch(1)
        lyrics_layout.addWidget(self.lyrics, 10)
        lyrics_layout.addStretch(1)
        stage.addWidget(self.lyrics_host)
        self.lyrics_host.hide()
        self.actions = QWidget()
        action_layout = QVBoxLayout(self.actions)
        action_layout.setContentsMargins(20, 0, 20, 28)
        action_layout.setSpacing(14)
        self.presets = QWidget()
        presets = QHBoxLayout(self.presets)
        presets.setContentsMargins(0, 0, 0, 0)
        presets.addStretch()
        for minutes in (5, 15, 25, 45):
            presets.addWidget(button(f'{minutes} min', lambda checked=False, m=minutes: self.set_duration(m*60), 'ghost'))
        presets.addStretch()
        action_layout.addWidget(self.presets)
        controls = QHBoxLayout()
        controls.setSpacing(10)
        controls.addStretch()
        self.reset_btn = button(glyph='reset', callback=self.reset_timer, tip=self.tr('重置', 'Reset'))
        self.reset_btn.setFixedSize(42, 42)
        self.start_btn = button(self.tr('开始计时', 'Start timer'), self.toggle_timer, 'primary', 'play')
        self.start_btn.setMinimumSize(128, 42)
        self.time_btn = button(self.tr('设置时间', 'Set time'), self.edit_time, 'ghost')
        for btn in (self.reset_btn, self.start_btn, self.time_btn):
            controls.addWidget(btn)
        controls.addStretch()
        action_layout.addLayout(controls)
        stage.addWidget(self.actions)
        self.content.addWidget(self.stage, 1)
        self.build_footer()
        self.restore_btn = button(self.tr('退出专注', 'Leave focus'), self.toggle_focus, 'ghost', 'up')
        self.outer.addWidget(self.restore_btn, 0, Qt.AlignmentFlag.AlignHCenter)
        self.restore_btn.hide()
        self.toast = label('', 'muted', self)
        self.toast.setStyleSheet('QLabel { background: #2b313c; color: #e0e7f5; border: 1px solid #465166; border-radius: 9px; padding: 12px 18px; }')
        self.toast.hide()
        self.toast_timer = QTimer(self)
        self.toast_timer.setSingleShot(True)
        self.toast_timer.timeout.connect(self.toast.hide)
        try:
            self.shell.load_background()
        except ValueError:
            self.preferences.bg_path = ''
            QTimer.singleShot(400, lambda: self.notify(self.tr('原背景无法读取，已使用纯色背景。', 'Background unavailable; using a solid color.')))
        self.timer = QTimer(self)
        self.timer.setInterval(100)
        self.timer.timeout.connect(self.tick)
        self.timer.start()
        self._frame_key = None
        self.shortcuts = []
        for key, callback in [('Space', self.toggle_timer), ('Ctrl+R', self.reset_timer),
                              ('F11', self.toggle_fullscreen), ('Ctrl+,', self.toggle_inspector),
                              ('Escape', self.escape), ('Ctrl+F', self.toggle_focus)]:
            shortcut = QShortcut(QKeySequence(key), self)
            shortcut.activated.connect(callback)
            self.shortcuts.append(shortcut)
        self.space_shortcut = self.shortcuts[0]
        QApplication.instance().focusChanged.connect(self.focus_changed)
        self.setWindowFlag(Qt.WindowType.WindowStaysOnTopHint, self.preferences.always_on_top)
        self.refresh()

    def tr(self, chinese, english):
        return english if self.preferences.lang == 'en' else chinese

    def focus_changed(self, old, current):
        from PySide6.QtWidgets import QAbstractSpinBox
        self.space_shortcut.setEnabled(not isinstance(current, (QLineEdit, QPlainTextEdit, QAbstractSpinBox)))

    def build_header(self):
        self.header = TitleBar()
        self.header.setFixedHeight(82)
        layout = QHBoxLayout(self.header)
        layout.setContentsMargins(26, 18, 15, 14)
        logo = QLabel()
        logo.setPixmap(icon('clock', '#bdcde8', 28).pixmap(28, 28))
        layout.addWidget(logo)
        brand = label('MOMENT')
        brand.setStyleSheet('font-family: "Segoe UI"; font-size: 13px; font-weight: 600; letter-spacing: 2px;')
        layout.addWidget(brand)
        layout.addStretch()
        self.modes = Segmented([self.tr('时钟', 'Clock'), self.tr('正计时', 'Stopwatch'), self.tr('倒计时', 'Timer'), self.tr('番茄钟', 'Pomodoro')])
        self.modes.selected.connect(lambda index: self.change_mode(('clock', 'countup', 'countdown', 'pomodoro')[index]))
        layout.addWidget(self.modes)
        layout.addStretch()
        for glyph, title, action in [('focus', self.tr('专注模式', 'Focus mode'), self.toggle_focus),
            ('settings', self.tr('个性化设置', 'Personalize'), self.toggle_inspector),
            ('minus', self.tr('最小化', 'Minimize'), self.showMinimized),
            ('square', self.tr('最大化 / 还原', 'Maximize / restore'), self.toggle_maximize),
            ('close', self.tr('关闭', 'Close'), self.close)]:
            control = button(glyph=glyph, callback=action, role='danger' if glyph == 'close' else 'ghost', tip=title)
            control.setFixedSize(32, 32)
            layout.addWidget(control)
        self.outer.insertWidget(0, self.header)

    def build_footer(self):
        self.footer = QWidget()
        layout = QHBoxLayout(self.footer)
        layout.setContentsMargins(28, 8, 14, 14)
        self.status = label('', 'muted')
        layout.addWidget(self.status)
        layout.addStretch()
        lyrics_btn = button(self.tr('歌词', 'Lyrics'), self.toggle_lyrics, 'ghost', 'music')
        lyrics_btn.setCheckable(True)
        lyrics_btn.setChecked(not self.lyrics_host.isHidden())
        lyrics_btn.setStyleSheet('QPushButton:checked { background: #303a4d; color: #e0e9fc; }')
        self.lyrics_btn = lyrics_btn
        layout.addWidget(lyrics_btn)
        layout.addWidget(button(self.tr('全屏', 'Fullscreen')+'   F11', self.toggle_fullscreen, 'ghost', 'expand'))
        layout.addWidget(button(self.tr('悬浮窗', 'Mini window'), self.show_floating, 'ghost', 'square'))
        grip = QSizeGrip(self)
        grip.setFixedSize(14, 14)
        layout.addWidget(grip, 0, Qt.AlignmentFlag.AlignBottom)
        self.outer.addWidget(self.footer)

    def toggle_lyrics(self):
        self.set_lyrics_visible(self.lyrics_host.isHidden())

    def set_lyrics_visible(self, visible):
        self.face.setMinimumHeight(174 if visible else 280)
        self.actions.layout().setContentsMargins(20, 0, 20, 14 if visible else 28)
        self.lyrics_host.setVisible(visible)
        self.lyrics_btn.setChecked(visible)
        if visible:
            self.lyrics.start()
        else:
            self.lyrics.stop()

    def show_lyrics_from_floating(self):
        self.restore_floating()
        self.set_lyrics_visible(True)

    def date_text(self):
        now = time.localtime(self.model.wall()+self.model.clock_offset)
        if self.preferences.lang == 'en':
            return time.strftime('%A, %B %d', now)
        return f'{now.tm_year} 年 {now.tm_mon} 月 {now.tm_mday} 日    星期'+'一二三四五六日'[now.tm_wday]

    def mode_caption(self):
        if self.model.mode == 'pomodoro':
            return self.pomodoro_caption()
        if self.model.finished:
            return self.tr('这一段专注，完成了。', 'A moment well spent.')
        if self.model.running:
            return self.tr('计时进行中', 'In progress')
        if self.model.elapsed_before:
            return self.tr('已暂停，按下继续即可回来。', 'Paused. Continue when you are ready.')
        return self.tr('准备好，开始下一段专注。', 'Ready for your next moment.')

    def pomodoro_caption(self):
        phase = {'work': self.tr('专注', 'Focus'), 'short': self.tr('短休息', 'Short break'), 'long': self.tr('长休息', 'Long break')}[self.model.phase]
        return f'{phase} · '+self.tr(f'已完成 {self.model.completed} 轮', f'{self.model.completed} completed')

    def show_floating(self):
        if self.floating is None:
            self.floating = FloatingClock(self)
            screen = self.screen().availableGeometry()
            self.floating.move(screen.right()-340, screen.top()+36)
        self.floating.sync()
        self.hide()
        self.floating.show()
        self.floating.raise_()

    def restore_floating(self):
        if self.floating:
            self.floating.hide()
        self.show()
        self.raise_()
        self.activateWindow()

    def change_mode(self, mode):
        self.model.set_mode(mode)
        self.refresh()

    def refresh(self):
        model = self.model
        clock = model.mode == 'clock'
        self.modes.set_index(('clock', 'countup', 'countdown', 'pomodoro').index(model.mode))
        self.reset_btn.setVisible(not clock or bool(model.clock_offset))
        self.start_btn.setVisible(not clock)
        self.presets.setVisible(model.mode == 'countdown')
        self.time_btn.setText(self.tr('调整时间', 'Adjust time') if clock else self.tr('设置时长', 'Set duration'))
        if model.mode == 'pomodoro':
            self.time_btn.setText(self.tr('番茄钟计划', 'Pomodoro plan'))
        self.start_btn.setIcon(icon('pause' if model.running else 'play', '#171c26'))
        self.start_btn.setText(self.tr('暂停', 'Pause') if model.running else (
            self.tr('重新开始', 'Start again') if model.finished else (
            self.tr('继续', 'Continue') if model.elapsed_before else self.tr('开始计时', 'Start timer'))))
        if model.mode == 'pomodoro' and model.finished:
            self.start_btn.setText(self.tr('开始下一段', 'Start next phase'))
        if clock:
            self.status.setText(self.tr('●  本地时间 · 自动同步', '●  Local time · live') if not model.clock_offset else self.tr('●  自定义时间', '●  Custom time'))
        else:
            self.status.setText(self.tr('●  已完成', '●  Complete') if model.finished else (
                self.tr('●  计时中', '●  Running') if model.running else self.tr('○  待开始 / 暂停', '○  Ready / paused')))
        self.face.update()
        if self.floating:
            self.floating.sync()

    def tick(self):
        if self.model.tick():
            if self.preferences.sound:
                QApplication.beep()
            self.notify(self.tr('本段完成，点击开始下一段继续。', 'Phase complete. Start the next phase when ready.') if self.model.mode == 'pomodoro' else self.tr('倒计时结束。休息一下吧。', 'Timer complete. Take a breath.'))
            self.refresh()
        key = (self.model.display(self.preferences.show_seconds), self.model.running, self.model.finished,
               int(self.model.progress()*200), self.model.mode)
        if key != self._frame_key:
            self._frame_key = key
            self.face.update()
            if self.floating:
                self.floating.sync()

    def toggle_timer(self):
        if isinstance(QApplication.focusWidget(), (QPlainTextEdit, QLineEdit, QAbstractSpinBox)):
            return
        self.model.tick()
        self.model.toggle()
        self.refresh()

    def reset_timer(self):
        if self.model.mode == 'clock':
            self.model.clock_offset = 0
        self.model.reset()
        if self.model.mode == 'pomodoro':
            self.model.reset_pomodoro()
        self.refresh()

    def set_duration(self, seconds):
        self.model.set_seconds(seconds)
        self.refresh()

    def edit_time(self):
        if self.model.mode == 'pomodoro':
            dialog = PomodoroDialog(self)
            if dialog.exec() == QDialog.DialogCode.Accepted:
                values = dialog.values()
                self.model.configure_pomodoro(*values)
                for key, value in zip(('work', 'short', 'long', 'rounds'), values):
                    setattr(self.preferences, 'pomodoro_'+key, value)
                self.save_timer.start()
                self.refresh()
            return
        if self.model.mode == 'clock':
            now = time.localtime(self.model.wall()+self.model.clock_offset)
            seconds = now.tm_hour*3600 + now.tm_min*60 + now.tm_sec
        else:
            seconds = self.model.duration if self.model.mode == 'countdown' else int(self.model.elapsed())
        dialog = TimeDialog(self, seconds, self.model.mode == 'clock', self.model.mode == 'countdown', self.preferences.lang == 'en')
        if dialog.exec() == QDialog.DialogCode.Accepted:
            self.model.set_seconds(dialog.seconds())
            self.refresh()

    def toggle_inspector(self):
        if self.focus_mode:
            self.toggle_focus()
        if self.inspector:
            self.inspector.setVisible(not self.inspector.isVisible())
        else:
            self.inspector = Inspector(self)
            self.content.addWidget(self.inspector)
        self.face.update()

    def rebuild_inspector(self, index=0):
        visible = self.inspector is not None and self.inspector.isVisible()
        if self.inspector:
            self.content.removeWidget(self.inspector)
            self.inspector.hide()
            self.inspector.deleteLater()
        self.inspector = Inspector(self)
        self.content.addWidget(self.inspector)
        self.inspector.tabs.set_index(index)
        self.inspector.pages.setCurrentIndex(index)
        self.inspector.setVisible(visible)

    def change(self, key, value):
        setattr(self.preferences, key, value)
        if key == 'always_on_top':
            state = self.windowState()
            self.setWindowFlag(Qt.WindowType.WindowStaysOnTopHint, value)
            self.setWindowState(state)
            self.show()
        if key in ('bg_color', 'bg_scale_percent', 'dim_percent'):
            self.shell.update()
        self.face.update()
        self.save_timer.start()

    def pick_color(self, key):
        dialog = ColorDialog(self, getattr(self.preferences, key), self.preferences.lang == 'en')
        if dialog.exec() == QDialog.DialogCode.Accepted:
            self.set_background_color(dialog.value) if key == 'bg_color' else self.change(key, dialog.value)

    def set_background_color(self, color):
        self.preferences.bg_path = ''
        self.shell.load_background()
        self.change('bg_color', color)
        self.update_image_caption()

    def choose_image(self):
        dialog = QFileDialog(self, self.tr('导入背景图片', 'Import background'))
        dialog.setOption(QFileDialog.Option.DontUseNativeDialog, True)
        dialog.setFileMode(QFileDialog.FileMode.ExistingFile)
        dialog.setNameFilter('Images (*.png *.jpg *.jpeg *.webp *.bmp *.gif)')
        dialog.setStyleSheet(STYLE)
        dialog.resize(860, 540)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            previous = self.preferences.bg_path
            self.preferences.bg_path = dialog.selectedFiles()[0]
            try:
                self.shell.load_background()
            except ValueError as error:
                self.preferences.bg_path = previous
                self.notify(self.tr('图片无法读取：', 'Cannot read image: ')+str(error))
                return
            self.update_image_caption()
            self.save_timer.start()

    def update_image_caption(self):
        if self.inspector:
            self.inspector.image_caption.setText(Path(self.preferences.bg_path).name or self.tr('选择一张照片作为背景', 'Choose a background photo'))

    def remove_image(self):
        self.preferences.bg_path = ''
        self.shell.load_background()
        self.update_image_caption()
        self.save_timer.start()

    def reset_appearance(self):
        defaults = Preferences()
        for key in ('text_color', 'desc_color', 'bg_color', 'bg_path', 'time_font_family',
                    'text_font_family', 'time_font_size', 'text_font_size', 'bg_scale_percent',
                    'dim_percent', 'time_bold', 'text_bold', 'time_shadow', 'show_seconds', 'show_date'):
            setattr(self.preferences, key, getattr(defaults, key))
        self.shell.load_background()
        self.rebuild_inspector()
        self.save_timer.start()
        self.face.update()

    def set_language(self, language):
        self.preferences.lang = language
        self.lyrics.retranslate()
        self.outer.removeWidget(self.header)
        self.header.hide()
        self.header.deleteLater()
        self.build_header()
        self.outer.removeWidget(self.footer)
        self.footer.hide()
        self.footer.deleteLater()
        self.build_footer()
        self.restore_btn.setText(self.tr('退出专注', 'Leave focus'))
        self.rebuild_inspector(3)
        self.header.setVisible(not self.focus_mode)
        self.footer.setVisible(not self.focus_mode)
        self.refresh()
        self.save_timer.start()

    def toggle_fullscreen(self):
        self.showNormal() if self.isFullScreen() else self.showFullScreen()

    def changeEvent(self, event):
        super().changeEvent(event)
        if event.type() == QEvent.Type.WindowStateChange:
            expanded = self.isFullScreen() or self.isMaximized()
            self.shell.setProperty('edgeToEdge', expanded)
            self.shell.style().unpolish(self.shell)
            self.shell.style().polish(self.shell)
            inset = 0 if expanded else 1
            self.outer.setContentsMargins(inset, inset, inset, inset)
            self.shell.update()

    def toggle_maximize(self):
        self.showNormal() if self.isMaximized() else self.showMaximized()

    def toggle_focus(self):
        self.focus_mode = not self.focus_mode
        self.shell.update()
        self.header.setVisible(not self.focus_mode)
        self.actions.setVisible(not self.focus_mode)
        self.footer.setVisible(not self.focus_mode)
        self.restore_btn.setVisible(self.focus_mode)
        if self.inspector:
            self.inspector.hide()

    def escape(self):
        if self.focus_mode:
            self.toggle_focus()
        elif self.inspector and self.inspector.isVisible():
            self.inspector.hide()
        elif self.isFullScreen():
            self.showNormal()

    def notify(self, message):
        self.toast.setText(message)
        self.toast.adjustSize()
        self.toast.move(max(12, (self.width()-self.toast.width())//2), self.height()-100)
        self.toast.show()
        self.toast.raise_()
        self.toast_timer.start(5000)

    def about(self):
        dialog = Modal(self, 'Moment '+APP_VERSION, self.tr('全屏桌面时钟 · 用心对待每一刻', 'Desktop Clock · make room for time'))
        info = label('CrystalXHorizon / Full-Screen-Clock\n\nMIT License\n\nQt for Python (PySide6) / Qt\nLGPL v3 / GPL v3 / Commercial\nhttps://www.qt.io/licensing/\n\nQt dynamically linked; source: https://code.qt.io/\nLicense texts are included in the application package.')
        info.setWordWrap(True)
        info.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        dialog.body.addWidget(info)
        dialog.body.addWidget(button(self.tr('完成', 'Done'), dialog.accept, 'primary'))
        dialog.exec()

    def save(self):
        try:
            self.store.save(self.preferences)
        except OSError:
            self.notify(self.tr('设置未能保存，请检查配置目录权限。', 'Settings could not be saved. Check folder permissions.'))

    def closeEvent(self, event):
        self.set_lyrics_visible(False)
        if self.floating:
            self.floating.hide()
            self.floating.deleteLater()
            self.floating = None
        self.timer.stop()
        self.save_timer.stop()
        self.save()
        super().closeEvent(event)


def main():
    app = QApplication(sys.argv)
    app.setApplicationName('Moment')
    app.setOrganizationName('CrystalXHorizon')
    app.setStyle('Fusion')
    app.setWindowIcon(QIcon(str(Path(__file__).parent/'assets'/'moment.ico')))
    app.setFont(QFont('Microsoft YaHei UI', 10))
    from PySide6.QtCore import QStandardPaths
    runtime = Path(sys.executable).parent if getattr(sys, 'frozen', False) else Path(__file__).parent
    config = Path(QStandardPaths.writableLocation(QStandardPaths.StandardLocation.AppConfigLocation))/'preferences.json'
    smoke = '--smoke-test' in sys.argv
    store = PreferenceStore(config, runtime/'user_state.json', '--preview' in sys.argv or smoke)
    window = ClockWindow(store)
    window.show()
    if smoke:
        from winrt.windows.foundation import collections
        from winrt.windows.media import control
        window.toggle_lyrics()
        window.change_mode('pomodoro')
        plan = PomodoroDialog(window)
        plan.values()
        window.show_floating()
        window.restore_floating()
        window.toggle_inspector()
        def finish_smoke():
            failed = window.lyrics.media_error
            window.close()
            app.exit(int(failed))
        QTimer.singleShot(3200, finish_smoke)
    sys.exit(app.exec())
