"""Shared visual language for the main window, inspector and every dialog."""
from pathlib import Path
from PySide6.QtCore import Qt, QRectF, QSize, Signal, QPropertyAnimation, QEasingCurve, Property
from PySide6.QtGui import QColor, QFont, QIcon, QPainter, QPixmap, QPen
from PySide6.QtSvg import QSvgRenderer
from PySide6.QtWidgets import (QWidget, QFrame, QLabel, QPushButton, QCheckBox,
    QHBoxLayout, QVBoxLayout, QDialog, QLineEdit, QSlider, QSpinBox, QButtonGroup)


STYLE = '''
QWidget { color: #f0f1f4; font-family: 'Microsoft YaHei UI'; font-size: 12px; }
QMainWindow, QDialog { background: #111215; }
QFrame#shell { background: #111215; border: 1px solid #303238; border-radius: 16px; }
QFrame#shell[edgeToEdge='true'] { border: none; border-radius: 0; }
QFrame#inspector { background: #191b20; border-left: 1px solid #2b2d33; }
QFrame#card { background: #202228; border: 1px solid #303239; border-radius: 14px; }
QFrame#segment { background: #202228; border: 1px solid #2a2c32; border-radius: 12px; }
QLabel { background: transparent; }
QLabel[role='muted'] { color: #91959f; font-size: 11px; }
QLabel[role='section'] { color: #7f8490; font-size: 10px; font-weight: 600; }
QLabel[role='title'] { font-size: 22px; font-weight: 600; }
QLabel[role='error'] { color: #ff9b93; }
QPushButton { background: #292c33; border: 1px solid #34373f; border-radius: 9px;
  padding: 9px 14px; color: #dfe1e7; }
QPushButton:hover { background: #343840; border-color: #50545d; }
QPushButton:pressed { background: #1c1f24; }
QPushButton:focus { border-color: #b3c6f1; }
QPushButton:disabled { color: #5d626c; background: #1c1f24; border-color: #25282e; }
QPushButton[role='primary'] { background: #dfe7f6; color: #171c26; border-color: #dfe7f6; font-weight: 600; }
QPushButton[role='primary']:hover { background: #ffffff; }
QPushButton[role='ghost'] { background: transparent; border: 1px solid transparent; color: #999faa; }
QPushButton[role='ghost']:hover { background: #282b32; color: #f0f1f4; }
QPushButton[role='tab'] { border: none; background: transparent; color: #9298a5; padding: 8px 15px; }
QPushButton[role='tab']:checked { background: #3b3f48; color: white; }
QPushButton[role='tab']:hover { color: #ffffff; }
QPushButton[role='danger']:hover { background: #be484e; color: white; }
QLineEdit, QSpinBox, QTimeEdit, QPlainTextEdit, QComboBox { background: #15171c; border: 1px solid #373b44;
  border-radius: 8px; padding: 8px 10px; selection-background-color: #526787; }
QLineEdit:focus, QSpinBox:focus, QTimeEdit:focus, QPlainTextEdit:focus, QComboBox:focus { border-color: #a6b9df; }
QComboBox { min-height: 22px; padding-right: 25px; }
QComboBox::drop-down { border: none; width: 23px; }
QComboBox::down-arrow { image: url(CHEVRON_ASSET); width: 12px; height: 12px; }
QComboBox QAbstractItemView { background: #252830; color: #e8eaf0; padding: 6px;
  selection-background-color: #404855; border: 1px solid #3b414c; outline: none; }
QSpinBox::up-button, QSpinBox::down-button { width: 0; border: 0; }
QSlider::groove:horizontal { height: 4px; background: #3e424b; border-radius: 2px; }
QSlider::sub-page:horizontal { background: #b7c9e8; border-radius: 2px; }
QSlider::handle:horizontal { width: 14px; height: 14px; margin: -5px 0;
 background: #f2f4f8; border: 1px solid #dee5ef; border-radius: 7px; }
QSlider::handle:horizontal:hover { background: white; border: 2px solid #a8bee5; }
QScrollArea { border: none; background: transparent; }
QScrollBar:vertical { background: transparent; width: 5px; margin: 5px 0; }
QScrollBar::handle:vertical { background: #454a54; border-radius: 2px; min-height: 30px; }
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }
QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical { background: transparent; }
QToolTip { background: #292d35; color: #e9ecf2; border: 1px solid #444954; padding: 6px; }
QMenu { background: #24272e; border: 1px solid #41454e; padding: 7px; }
QMenu::item { padding: 9px 24px; border-radius: 5px; }
QMenu::item:selected { background: #3c4453; }
QFileDialog, QFileDialog QWidget { background-color: #1b1e24; color: #e9ebf2; }
QTreeView, QListView { background: #15181d; border: 1px solid #363b45;
 selection-background-color: #3b475c; outline: none; padding: 4px; }
QHeaderView::section { background: #262b33; padding: 8px; border: none; color: #aab1be; }
'''.replace('CHEVRON_ASSET', (Path(__file__).parent/'assets'/'chevron.svg').as_posix())


ICONS = {
 'clock': '<circle cx="12" cy="12" r="8.5"/><path d="M12 6v6l4 2"/>',
 'play': '<path d="m9 5 10 7-10 7Z"/>',
 'pause': '<path d="M8 5v14M16 5v14"/>',
 'music': '<path d="M9 17V6l11-2v11M9 9l11-2"/><ellipse cx="6" cy="17" rx="3" ry="2.5"/><ellipse cx="17" cy="15" rx="3" ry="2.5"/>',
 'reset': '<path d="M4 10a8 8 0 1 1 1 8M4 4v6h6"/>',
 'settings': '<path d="M4 6h16M4 12h16M4 18h16"/><circle cx="9" cy="6" r="2"/><circle cx="16" cy="12" r="2"/><circle cx="8" cy="18" r="2"/>',
 'expand': '<path d="M9 4H4v5m11-5h5v5M4 15v5h5m6 0h5v-5"/>',
 'close': '<path d="m6 6 12 12M18 6 6 18"/>',
 'minus': '<path d="M5 12h14"/>',
 'square': '<rect x="5" y="5" width="14" height="14" rx="2"/>',
 'image': '<rect x="3" y="4" width="18" height="16" rx="3"/><circle cx="8" cy="9" r="1.5"/><path d="m4 17 5-5 4 4 3-3 5 5"/>',
 'arrow': '<path d="M5 12h14m-5-5 5 5-5 5"/>',
 'focus': '<path d="M8 3H3v5m13-5h5v5M3 16v5h5m8 0h5v-5"/><circle cx="12" cy="12" r="3"/>',
 'check': '<path d="m5 12 4 4 10-10"/>',
 'up': '<path d="m6 14 6-6 6 6"/>',
}


def icon(name, color='#c7ccd7', size=20):
    svg = f'<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24"><g fill="none" stroke="{color}" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round">{ICONS[name]}</g></svg>'
    pixmap = QPixmap(size * 3, size * 3)
    pixmap.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pixmap)
    QSvgRenderer(svg.encode()).render(painter)
    painter.end()
    pixmap.setDevicePixelRatio(3)
    return QIcon(pixmap)


def label(text, role='', parent=None):
    widget = QLabel(text, parent)
    if role:
        widget.setProperty('role', role)
    return widget


def button(text='', callback=None, role='', glyph=None, tip=''):
    widget = QPushButton(text)
    widget.setCursor(Qt.CursorShape.PointingHandCursor)
    if callback:
        widget.clicked.connect(callback)
    if role:
        widget.setProperty('role', role)
    if glyph:
        widget.setIcon(icon(glyph, '#171c26' if role == 'primary' else '#c7ccd7'))
        widget.setIconSize(QSize(18, 18))
    if tip:
        widget.setToolTip(tip)
        widget.setAccessibleName(tip)
    return widget


def row(*widgets):
    layout = QHBoxLayout()
    layout.setSpacing(10)
    for widget in widgets:
        if widget is None:
            layout.addStretch()
        else:
            layout.addWidget(widget)
    return layout


class Segmented(QFrame):
    selected = Signal(int)

    def __init__(self, texts):
        super().__init__()
        self.setObjectName('segment')
        layout = QHBoxLayout(self)
        layout.setContentsMargins(4, 4, 4, 4)
        layout.setSpacing(2)
        self.group = QButtonGroup(self)
        self.buttons = []
        for index, text in enumerate(texts):
            btn = button(text, role='tab')
            btn.setCheckable(True)
            self.group.addButton(btn, index)
            layout.addWidget(btn)
            self.buttons.append(btn)
        self.group.idClicked.connect(self.selected)
        self.set_index(0)

    def set_index(self, index):
        self.buttons[index].setChecked(True)


class Switch(QCheckBox):
    def __init__(self, checked=False, parent=None):
        super().__init__(parent)
        self.setChecked(checked)
        self.setFixedSize(40, 24)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)

    def hitButton(self, position):
        return self.rect().contains(position)

    def paintEvent(self, _):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setPen(QPen(QColor('#b7c9e8'), 1) if self.hasFocus() else Qt.PenStyle.NoPen)
        painter.setBrush(QColor('#a6badf' if self.isChecked() else '#444953'))
        painter.drawRoundedRect(QRectF(1, 2, 38, 20), 10, 10)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor('#ffffff' if not self.isChecked() else '#1d2636'))
        painter.drawEllipse(QRectF(22 if self.isChecked() else 4, 5, 14, 14))


class SliderField(QWidget):
    changed = Signal(int)

    def __init__(self, name, low, high, value, suffix=''):
        super().__init__()
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 4, 0, 4)
        layout.setSpacing(10)
        self.number = QSpinBox()
        self.number.setRange(low, high)
        self.number.setSuffix(suffix)
        self.number.setValue(value)
        self.number.setFixedWidth(78)
        self.number.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.number.setAccessibleName(name)
        layout.addLayout(row(label(name), None, self.number))
        self.slider = QSlider(Qt.Orientation.Horizontal)
        self.slider.setRange(low, high)
        self.slider.setValue(value)
        self.slider.setAccessibleName(name)
        layout.addWidget(self.slider)
        self.slider.valueChanged.connect(self.number.setValue)
        self.number.valueChanged.connect(self.slider.setValue)
        self.number.valueChanged.connect(self.changed)


class Modal(QDialog):
    def __init__(self, parent, title, subtitle):
        super().__init__(parent)
        self.setWindowFlags(Qt.WindowType.Dialog | Qt.WindowType.FramelessWindowHint)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setStyleSheet(STYLE)
        self.setMinimumWidth(440)
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        shell = QFrame()
        shell.setObjectName('shell')
        outer.addWidget(shell)
        self.body = QVBoxLayout(shell)
        self.body.setContentsMargins(28, 24, 28, 26)
        self.body.setSpacing(18)
        close = button(glyph='close', callback=self.reject, role='ghost', tip='关闭 / Close')
        close.setFixedSize(32, 32)
        self.body.addLayout(row(label(title, 'title'), None, close))
        caption = label(subtitle, 'muted')
        caption.setWordWrap(True)
        self.body.addWidget(caption)

    def showEvent(self, event):
        super().showEvent(event)
        if self.parentWidget():
            center = self.parentWidget().window().frameGeometry().center()
            self.move(center - self.rect().center())


class TimeDialog(Modal):
    def __init__(self, parent, seconds, clock=False, countdown=True, english=False):
        self.english, self.clock, self.countdown = english, clock, countdown
        title = ('Set time' if clock else 'Set duration') if english else ('设置时间' if clock else '设置时长')
        super().__init__(parent, title, 'Hours · Minutes · Seconds' if english else '让下一段时间，从这里开始。')
        self.fields = []
        numbers = QHBoxLayout()
        numbers.setSpacing(12)
        for index, (name, value, maximum) in enumerate(zip(
            ('HOURS', 'MINUTES', 'SECONDS') if english else ('小时', '分钟', '秒'),
            (seconds // 3600, seconds // 60 % 60, seconds % 60),
            (23 if clock else 99, 59, 59))):
            column = QVBoxLayout()
            field = QSpinBox()
            field.setRange(0, maximum)
            field.setValue(value)
            field.setAlignment(Qt.AlignmentFlag.AlignCenter)
            field.setFixedSize(112, 88)
            field.setStyleSheet('QSpinBox { font-family: "Segoe UI Light"; font-size: 40px; border-radius: 14px; }')
            field.setAccessibleName(name)
            column.addWidget(field)
            unit = label(name, 'section')
            unit.setAlignment(Qt.AlignmentFlag.AlignCenter)
            column.addWidget(unit)
            numbers.addLayout(column)
            self.fields.append(field)
        self.body.addLayout(numbers)
        if not clock and countdown:
            presets = QHBoxLayout()
            for minutes in (5, 15, 25, 45):
                btn = button(f'{minutes} min' if english else f'{minutes} 分钟',
                             lambda checked=False, m=minutes: self.set_duration(m * 60), role='ghost')
                presets.addWidget(btn)
            self.body.addLayout(presets)
        self.error = label('', 'error')
        self.body.addWidget(self.error)
        self.body.addLayout(row(None, button('Cancel' if english else '取消', self.reject, 'ghost'),
                                button('Apply' if english else '应用', self.validate, 'primary')))

    def set_duration(self, seconds):
        for field, value in zip(self.fields, (seconds // 3600, seconds // 60 % 60, seconds % 60)):
            field.setValue(value)

    def seconds(self):
        for field in self.fields:
            field.interpretText()
        return sum(field.value() * unit for field, unit in zip(self.fields, (3600, 60, 1)))

    def validate(self):
        if not self.clock and self.countdown and self.seconds() == 0:
            self.error.setText('Choose a duration above zero.' if self.english else '倒计时时长需要大于零。')
            return
        self.accept()


class ColorDialog(Modal):
    def __init__(self, parent, value, english=False):
        super().__init__(parent, 'Custom color' if english else '自定义颜色',
                         'A little color, your way.' if english else '选择一种适合当下的颜色。')
        self.english = english
        self.preview = QFrame()
        self.preview.setFixedHeight(76)
        self.body.addWidget(self.preview)
        self.hex = QLineEdit(value.upper())
        self.hex.setMaxLength(7)
        self.hex.setAccessibleName('HEX')
        self.body.addLayout(row(label('HEX', 'section'), self.hex))
        self.fields = []
        color = QColor(value)
        for name, component in zip(('R', 'G', 'B'), color.getRgb()[:3]):
            field = SliderField(name, 0, 255, component)
            field.changed.connect(self.from_rgb)
            self.body.addWidget(field)
            self.fields.append(field)
        self.hex.editingFinished.connect(self.from_hex)
        self.error = label('', 'error')
        self.body.addWidget(self.error)
        self.body.addLayout(row(None, button('Cancel' if english else '取消', self.reject, 'ghost'),
                                button('Use color' if english else '使用此颜色', self.validate, 'primary')))
        self.from_rgb()

    def from_rgb(self):
        if len(self.fields) != 3:
            return
        self.value = QColor(*(field.number.value() for field in self.fields)).name().upper()
        self.hex.setText(self.value)
        self.preview.setStyleSheet(f'background: {self.value}; border-radius: 12px;')

    def from_hex(self):
        import re
        if not re.fullmatch(r'#[0-9a-fA-F]{6}', self.hex.text()):
            self.error.setText('Use #RRGGBB.' if self.english else '请输入 #RRGGBB 格式的颜色。')
            return False
        color = QColor(self.hex.text())
        for field, value in zip(self.fields, color.getRgb()[:3]):
            field.number.blockSignals(True)
            field.number.setValue(value)
            field.number.blockSignals(False)
            field.slider.blockSignals(True)
            field.slider.setValue(value)
            field.slider.blockSignals(False)
        self.from_rgb()
        self.error.clear()
        return True

    def validate(self):
        if self.from_hex():
            self.accept()
