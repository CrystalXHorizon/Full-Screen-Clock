import os
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
from pathlib import Path
import tempfile
import time
import unittest
from unittest.mock import patch
from PySide6.QtWidgets import QApplication, QDialog, QComboBox, QPlainTextEdit
from PySide6.QtCore import QPoint, Qt
from PySide6.QtTest import QTest
from PySide6.QtGui import QColor, QFontDatabase, QImage
from clock_core import PreferenceStore
from lyrics_core import Playback, Track, parse_lrc
from qt_clock import ClockWindow
from qt_widgets import TimeDialog, ColorDialog, Switch

APP = QApplication.instance() or QApplication([])
for font_file in ('segoeui.ttf', 'segoeuil.ttf', 'msyh.ttc'):
    QFontDatabase.addApplicationFont('C:/Windows/Fonts/'+font_file)
APP.setStyle('Fusion')


class UITests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.window = ClockWindow(PreferenceStore(Path(self.temp.name)/'state.json', preview=True))
        self.window.show()
        APP.processEvents()

    def tearDown(self):
        self.window.close()
        self.window.deleteLater()
        APP.processEvents()
        self.temp.cleanup()

    def test_modes_and_timer_controls(self):
        QTest.mouseClick(self.window.modes.buttons[2], Qt.MouseButton.LeftButton)
        self.assertEqual(self.window.model.mode, 'countdown')
        QTest.mouseClick(self.window.start_btn, Qt.MouseButton.LeftButton)
        self.assertTrue(self.window.model.running)
        QTest.mouseClick(self.window.start_btn, Qt.MouseButton.LeftButton)
        self.assertFalse(self.window.model.running)
        QTest.mouseClick(self.window.reset_btn, Qt.MouseButton.LeftButton)
        self.assertEqual(self.window.model.display(), '00:25:00')

    @patch('lyrics_panel.WindowsMedia')
    def test_lyrics_stay_inside_the_main_window(self, monitor):
        monitor.return_value.updates = []
        window = self.window
        window.resize(840, 580)
        window.change_mode('countdown')
        window.toggle_inspector()
        self.assertFalse(window.lyrics.isVisible())
        window.lyrics_btn.click()
        APP.processEvents()
        panel = window.lyrics
        self.assertTrue(panel.isVisible())
        self.assertIs(panel.window(), window)
        self.assertLess(window.face.geometry().bottom(), window.lyrics_host.y())
        self.assertLess(window.lyrics_host.geometry().bottom(), window.actions.y())
        track = Track('cloudmusic.exe', 'Test track', 'Test artist')
        panel.receive(Playback(track, time.monotonic(), False, position=5))
        panel.lyrics_ready(parse_lrc('[00:01]First\n[00:09]Second'), 'local')
        self.assertEqual(panel.current.text(), 'First')
        window.set_language('en')
        self.assertIs(panel, window.lyrics)
        self.assertEqual(panel.current.text(), 'First')
        window.show_floating()
        self.assertFalse(panel.isVisible())
        window.show_lyrics_from_floating()
        self.assertTrue(panel.isVisible())
        monitor.assert_called_once()
        panel.collapse_btn.click()
        self.assertFalse(panel.isVisible())
        monitor.return_value.stop.assert_called_once()

    @patch('lyrics_panel.WindowsMedia')
    def test_lyrics_glass_picks_up_the_background_photo(self, monitor):
        monitor.return_value.updates = []
        window = self.window
        window.lyrics_btn.click()
        APP.processEvents()
        panel = window.lyrics
        point = panel.mapTo(window, QPoint(64, 63))

        def sample_photo(name, color):
            path = Path(self.temp.name) / (name + '.png')
            image = QImage(50, 50, QImage.Format.Format_RGB32)
            image.fill(QColor(color))
            self.assertTrue(image.save(str(path)))
            window.preferences.bg_path = str(path)
            window.shell.load_background()
            APP.processEvents()
            return window.grab().toImage().pixelColor(point)

        warm = sample_photo('warm', '#f03630')
        cool = sample_photo('cool', '#303bf0')
        self.assertGreater(warm.red(), warm.blue() + 30)
        self.assertGreater(cool.blue(), cool.red() + 30)
        window.remove_image()
        APP.processEvents()
        window.grab()
        self.assertTrue(panel.glass_photo.isNull())

    def test_fullscreen_photo_covers_edges_and_window_chrome(self):
        window = self.window
        path = Path(self.temp.name) / 'background.png'
        image = QImage(200, 100, QImage.Format.Format_RGB32)
        image.fill(QColor('#f02832'))
        self.assertTrue(image.save(str(path)))
        window.preferences.bg_path = str(path)
        window.preferences.bg_scale_percent = 40  # Legacy zoom may be below the new cover minimum.
        window.preferences.dim_percent = 0
        window.shell.load_background()
        window.toggle_fullscreen()
        APP.processEvents()
        self.assertTrue(window.isFullScreen())
        self.assertTrue(window.shell.property('edgeToEdge'))
        self.assertTrue(window.outer.contentsMargins().isNull())
        rendered = window.grab().toImage()
        for x, y in ((0, 0), (rendered.width()-1, 0), (0, rendered.height()-1),
                     (60, 40), (60, rendered.height()-40)):
            color = rendered.pixelColor(x, y)
            self.assertGreater(color.red(), 65, (x, y, color.name()))
            self.assertGreater(color.red(), color.blue()*2, (x, y, color.name()))
        window.remove_image()
        APP.processEvents()
        self.assertEqual(window.grab().toImage().pixelColor(0, 0), QColor('#111215'))
        window.toggle_fullscreen()
        APP.processEvents()
        self.assertFalse(window.shell.property('edgeToEdge'))
        self.assertEqual(window.outer.contentsMargins().left(), 1)

    def test_inspector_tabs_language_and_small_layout(self):
        self.window.toggle_inspector()
        self.window.resize(840, 580)
        APP.processEvents()
        for index in range(4):
            self.window.inspector.tabs.buttons[index].click()
            APP.processEvents()
            self.assertEqual(self.window.inspector.pages.currentIndex(), index)
            self.assertGreaterEqual(self.window.face.width(), 360)
        old_header = self.window.header
        self.window.set_language('en')
        self.assertFalse(old_header.isVisible())
        APP.processEvents()
        self.assertEqual(self.window.modes.buttons[0].text(), 'Clock')
        self.window.reset_appearance()
        APP.processEvents()
        self.assertEqual(self.window.preferences.time_font_size, 148)

    def test_switch_and_focus(self):
        self.window.toggle_inspector()
        APP.processEvents()
        control = next(s for s in self.window.inspector.findChildren(Switch) if s.accessibleName() == '加粗数字')
        previous = self.window.preferences.time_bold
        QTest.mouseClick(control, Qt.MouseButton.LeftButton)
        self.assertEqual(self.window.preferences.time_bold, not previous)
        self.window.toggle_focus()
        self.assertFalse(self.window.header.isVisible())
        self.assertTrue(self.window.restore_btn.isVisible())
        self.window.escape()
        self.assertTrue(self.window.header.isVisible())

    def test_text_editor_keeps_spaces_and_does_not_start_timer(self):
        self.window.change_mode('countdown')
        self.window.toggle_inspector()
        self.window.inspector.tabs.buttons[2].click()
        editor = self.window.inspector.findChild(QPlainTextEdit)
        editor.clear()
        editor.setFocus()
        APP.processEvents()
        QTest.keyClicks(editor, 'Make room for time')
        self.assertEqual(editor.toPlainText(), 'Make room for time')
        self.assertFalse(self.window.model.running)

    def test_time_dialog_cancel_validation_and_presets(self):
        dialog = TimeDialog(self.window, 1500)
        dialog.set_duration(0)
        dialog.validate()
        self.assertNotEqual(dialog.result(), QDialog.DialogCode.Accepted)
        self.assertTrue(dialog.error.text())
        dialog.set_duration(2700)
        dialog.validate()
        self.assertEqual(dialog.seconds(), 2700)
        self.assertEqual(dialog.result(), QDialog.DialogCode.Accepted)
        self.assertEqual(self.window.model.duration, 1500)
        dialog.deleteLater()

    def test_color_hex_and_rgb(self):
        dialog = ColorDialog(self.window, '#D3E0F8')
        self.assertEqual(dialog.value, '#D3E0F8')
        dialog.hex.setText('#nope')
        self.assertFalse(dialog.from_hex())
        dialog.hex.setText('#112233')
        self.assertTrue(dialog.from_hex())
        self.assertEqual([f.number.value() for f in dialog.fields], [17, 34, 51])
        dialog.fields[0].number.setValue(255)
        self.assertEqual(dialog.value, '#FF2233')
        dialog.deleteLater()


if __name__ == '__main__':
    unittest.main()
