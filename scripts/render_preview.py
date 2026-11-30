"""Render the actual Qt widgets offscreen for repeatable visual review."""
import os
os.environ['QT_QPA_PLATFORM'] = 'offscreen'
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from PySide6.QtWidgets import QApplication, QFileDialog
from PySide6.QtGui import QFont, QFontDatabase
from clock_core import PreferenceStore
from qt_clock import ClockWindow
from qt_widgets import TimeDialog, ColorDialog, STYLE

app = QApplication([])
for font_file in ('segoeui.ttf', 'segoeuil.ttf', 'msyh.ttc'):
    QFontDatabase.addApplicationFont('C:/Windows/Fonts/'+font_file)
app.setStyle('Fusion')
app.setFont(QFont('Microsoft YaHei UI', 10))
output = Path(__file__).resolve().parents[1]/'artifacts'/'preview'
output.mkdir(parents=True, exist_ok=True)
window = ClockWindow(PreferenceStore(output/'unused.json', preview=True))
window.model.wall = lambda: 1789090860
window.show()
app.processEvents()
window.grab().save(str(output/'main.png'))
window.toggle_inspector()
for index, name in enumerate(['appearance', 'background', 'text', 'settings']):
    window.inspector.tabs.set_index(index)
    window.inspector.pages.setCurrentIndex(index)
    app.processEvents()
    window.grab().save(str(output/(name+'.png')))
window.change_mode('countdown')
window.inspector.hide()
app.processEvents()
window.grab().save(str(output/'countdown.png'))
for name, dialog in [('time', TimeDialog(window, 1500)), ('color', ColorDialog(window, '#D3E0F8'))]:
    dialog.show()
    app.processEvents()
    dialog.grab().save(str(output/(name+'.png')))
    dialog.close()
window.set_language('en')
window.toggle_inspector()
window.resize(840, 580)
app.processEvents()
window.grab().save(str(output/'compact-en.png'))
picker = QFileDialog(window, 'Import background', str(output))
picker.setOption(QFileDialog.Option.DontUseNativeDialog, True)
picker.setFileMode(QFileDialog.FileMode.ExistingFile)
picker.setNameFilter('Images (*.png *.jpg *.jpeg *.webp *.bmp *.gif)')
picker.setStyleSheet(STYLE)
picker.resize(860, 540)
picker.show()
app.processEvents()
picker.grab().save(str(output/'file-picker.png'))
picker.close()
window.close()
window.show()
window.resize(1180, 760)
window.change_mode('pomodoro')
window.inspector.hide()
app.processEvents()
window.grab().save(str(output/'pomodoro.png'))
from qt_modes import PomodoroDialog
plan = PomodoroDialog(window)
plan.show()
app.processEvents()
plan.grab().save(str(output/'pomodoro-plan.png'))
plan.close()
window.show_floating()
app.processEvents()
window.floating.grab().save(str(output/'floating.png'))
window.restore_floating()
window.close()
print(output)
