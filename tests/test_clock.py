import json
import tempfile
import tkinter as tk
import unittest
from pathlib import Path
from unittest.mock import patch

from clock_app import FullscreenClockApp
from desktop_ui import enable_high_dpi

enable_high_dpi()


class ClockTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.path = Path(self.directory.name) / 'state.json'
        self.path_patch = patch.object(FullscreenClockApp, 'state_path', return_value=str(self.path))
        self.path_patch.start()
        self.root = tk.Tk()
        self.callback_errors = []
        self.root.report_callback_exception = lambda *error: self.callback_errors.append(error)
        self.app = FullscreenClockApp(self.root)
        self.root.update()

    def tearDown(self):
        self.app.quit_app()
        self.path_patch.stop()
        self.directory.cleanup()
        self.assertFalse(self.callback_errors, self.callback_errors)

    def test_rounded_buttons_invoke_and_disable(self):
        self.app._mode_buttons['countup'].invoke()
        self.assertEqual(self.app.mode, 'countup')
        self.app._refresh_controls()
        self.app._pause_button.invoke()
        self.assertTrue(self.app.paused)
        self.app.set_mode('clock')
        self.app._refresh_controls()
        self.app._pause_button.invoke()
        self.assertFalse(self.app.paused)

    def test_restore_appearance_and_preview_does_not_save(self):
        self.app.bg_color = '#123456'
        self.app.time_font_size = 240
        self.app.restore_minimal_appearance()
        self.assertEqual(self.app.bg_color, '#101012')
        self.assertEqual(self.app.time_font_family, 'Segoe UI Light')
        saved = self.path.read_text()
        self.app.preview = True
        self.app.bg_color = '#abcdef'
        self.app.save_user_state()
        self.assertEqual(self.path.read_text(), saved)

    def test_pause_uses_monotonic_time(self):
        with patch('clock_app.time.monotonic', return_value=100):
            self.app.set_mode('countup')
        with patch('clock_app.time.monotonic', return_value=110):
            self.app.toggle_pause()
        with patch('clock_app.time.monotonic', return_value=300):
            self.assertEqual(self.app.get_display_time()[0], '00:00:10')
            self.app.toggle_pause()
        with patch('clock_app.time.monotonic', return_value=305), patch('clock_app.time.time', return_value=0):
            self.assertEqual(self.app.get_display_time()[0], '00:00:15')

    def test_cancel_countdown_preserves_timer(self):
        self.app.set_mode('countup')
        self.app.toggle_pause()
        before = (self.app.mode, self.app.count_start, self.app.paused)
        with patch('clock_app.dark_askinteger', return_value=None):
            self.app.set_mode('countdown')
        self.assertEqual(before, (self.app.mode, self.app.count_start, self.app.paused))

    def test_countdown_completion_and_reset(self):
        with patch('clock_app.dark_askinteger', return_value=60), patch('clock_app.time.monotonic', return_value=100):
            self.app.set_mode('countdown')
        with patch('clock_app.time.monotonic', return_value=161):
            self.assertEqual(self.app.get_display_time()[0], '00:00:00')
            self.app.reset_mode_timer()
            self.assertEqual(self.app.get_display_time()[0], '00:01:00')

    def test_settings_roundtrip_and_validation(self):
        self.app.time_font_size = 180
        self.app.bg_color = '#123456'
        self.app.lang = 'en'
        self.app.save_user_state()
        self.app.time_font_size = 24
        self.app.load_user_state()
        self.assertEqual(self.app.time_font_size, 180)
        self.assertEqual(json.loads(self.path.read_text())['bg_color'], '#123456')
        self.path.write_text('{"time_font_size": 999, "desc_color": "#oops"}')
        before = self.app.desc_color
        self.app.load_user_state()
        self.assertEqual(self.app.time_font_size, 240)
        self.assertEqual(self.app.desc_color, before)

    def test_style_panel_reopens_and_language_switch(self):
        for _ in range(2):
            self.app.open_style_panel()
            self.root.update()
            self.app.style_panel.tk.call(self.app.style_panel.protocol('WM_DELETE_WINDOW'))
            self.assertIsNone(self.app.time_size_scale)
        self.app.open_style_panel()
        self.app.toggle_language()
        self.app.open_style_panel()
        self.root.update()
        self.assertTrue(self.app.style_panel.winfo_exists())

    def test_layout_at_minimum_size_in_both_languages(self):
        self.root.geometry('900x560')
        for _ in range(2):
            self.root.update()
            self.app.position_elements()
            self.assertLess(self.app.controls_container.winfo_reqwidth(), 900)
            left, _, right, _ = self.app.canvas.bbox(self.app.time_item)
            self.assertGreaterEqual(left, 0)
            self.assertLessEqual(right, 900)
            self.app.toggle_language()


if __name__ == '__main__':
    unittest.main()
