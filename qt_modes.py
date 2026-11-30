"""Pomodoro setup and a compact window sharing the main timer state."""
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QWidget, QFrame, QVBoxLayout, QHBoxLayout
from qt_widgets import STYLE, Modal, SliderField, button, label, row, icon


class PomodoroDialog(Modal):
    def __init__(self, owner):
        super().__init__(owner, owner.tr('番茄钟计划', 'Pomodoro plan'),
                         owner.tr('每段结束后手动开始下一段，让节奏由你掌握。修改计划会重置本轮。',
                                  'Start each next phase when ready. Applying a plan resets this session.'))
        self.fields = []
        for title, key, maximum in [(owner.tr('专注 · 分钟', 'Focus · minutes'), 'work', 180),
                                   (owner.tr('短休息 · 分钟', 'Short break · minutes'), 'short', 60),
                                   (owner.tr('长休息 · 分钟', 'Long break · minutes'), 'long', 120),
                                   (owner.tr('每几轮安排长休息', 'Sessions before a long break'), 'rounds', 12)]:
            field = SliderField(title, 2 if key == 'rounds' else 1, maximum, getattr(owner.preferences, 'pomodoro_'+key))
            self.fields.append(field)
            self.body.addWidget(field)
        self.body.addLayout(row(None, button(owner.tr('取消', 'Cancel'), self.reject, 'ghost'),
                                button(owner.tr('应用计划', 'Apply plan'), self.accept, 'primary')))

    def values(self):
        for field in self.fields:
            field.number.interpretText()
        return tuple(field.number.value() for field in self.fields)


class FloatingClock(QWidget):
    def __init__(self, owner):
        super().__init__(None, Qt.WindowType.Tool | Qt.WindowType.FramelessWindowHint | Qt.WindowType.WindowStaysOnTopHint)
        self.owner = owner
        self.setWindowTitle('Moment · 悬浮时钟')
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setStyleSheet(STYLE)
        self.setFixedSize(320, 190)
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        shell = QFrame()
        shell.setObjectName('shell')
        outer.addWidget(shell)
        layout = QVBoxLayout(shell)
        layout.setContentsMargins(18, 12, 18, 14)
        self.caption = label('MOMENT', 'muted')
        restore = button(glyph='expand', callback=owner.restore_floating, role='ghost', tip=owner.tr('返回主窗口', 'Restore window'))
        restore.setFixedSize(30, 30)
        layout.addLayout(row(self.caption, None, restore))
        self.digits = label('00:00:00')
        self.digits.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.digits.setStyleSheet('font-family: "Segoe UI Light"; font-size: 44px; color: #f5f5f7;')
        layout.addWidget(self.digits, 1)
        self.start = button('', owner.toggle_timer, 'primary')
        self.reset = button(glyph='reset', callback=owner.reset_timer, role='ghost', tip=owner.tr('重置', 'Reset'))
        lyrics = button(glyph='music', callback=owner.show_lyrics_from_floating, role='ghost',
                        tip=owner.tr('在主窗口显示歌词', 'Show lyrics in the main window'))
        layout.addLayout(row(self.reset, self.start, None, lyrics))
        # Empty space and labels act as a drag surface; buttons retain their actions.
        for widget in (shell, self.caption, self.digits):
            widget.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, False)
            widget.installEventFilter(self)

    def eventFilter(self, watched, event):
        from PySide6.QtCore import QEvent
        if event.type() == QEvent.Type.MouseButtonPress and event.button() == Qt.MouseButton.LeftButton:
            if self.windowHandle():
                self.windowHandle().startSystemMove()
        return super().eventFilter(watched, event)

    def sync(self):
        owner = self.owner
        self.digits.setText(owner.model.display(owner.preferences.show_seconds))
        self.caption.setText(owner.pomodoro_caption() if owner.model.mode == 'pomodoro' else 'MOMENT')
        self.start.setText(owner.start_btn.text())
        self.start.setIcon(owner.start_btn.icon())
        self.start.setVisible(owner.model.mode != 'clock')
        self.reset.setVisible(owner.model.mode != 'clock')

    def closeEvent(self, event):
        self.owner.restore_floating()
        event.accept()
