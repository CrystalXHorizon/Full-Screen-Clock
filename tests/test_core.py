import json
from pathlib import Path
import tempfile
import unittest
from clock_core import TimerModel, Preferences, PreferenceStore, format_time


class TimerTests(unittest.TestCase):
    def setUp(self):
        self.now = 100.0
        self.model = TimerModel(lambda: self.now, lambda: 0)

    def test_pause_resume_excludes_paused_time(self):
        self.model.set_mode('countup')
        self.model.toggle()
        self.now += 12
        self.model.toggle()
        self.now += 100
        self.assertEqual(self.model.display(), '00:00:12')
        self.model.toggle()
        self.now += 3
        self.assertEqual(self.model.display(), '00:00:15')

    def test_countdown_completion_is_once_and_restart_works(self):
        self.model.set_mode('countdown')
        self.model.set_seconds(60)
        self.model.toggle()
        self.now += 59.2
        self.assertEqual(self.model.display(), '00:00:01')
        self.now += 1
        self.assertTrue(self.model.tick())
        self.assertFalse(self.model.tick())
        self.assertFalse(self.model.running)
        self.assertEqual(self.model.display(), '00:00:00')
        self.model.toggle()
        self.assertEqual(self.model.display(), '00:01:00')

    def test_reset_and_switch(self):
        self.model.set_mode('countup')
        self.model.toggle()
        self.now += 5
        self.model.set_mode('countup')
        self.assertEqual(self.model.display(), '00:00:05')
        self.model.set_mode('countdown')
        self.assertEqual(self.model.display(), '00:25:00')
        self.assertFalse(self.model.running)

    def test_invalid_values_leave_state_unchanged(self):
        for value in (-1, 86400):
            with self.assertRaises(ValueError):
                self.model.set_seconds(value)
        self.assertEqual(self.model.clock_offset, 0)
        self.model.set_mode('countdown')
        with self.assertRaises(ValueError):
            self.model.set_seconds(0)
        self.assertEqual(self.model.duration, 1500)

    def test_format_bounds(self):
        self.assertEqual(format_time(-10), '00:00:00')
        self.assertEqual(format_time(999999), '99:59:59')


class SettingsTests(unittest.TestCase):
    def test_legacy_migration_roundtrip_and_preview(self):
        with tempfile.TemporaryDirectory() as directory:
            old = Path(directory)/'user_state.json'
            new = Path(directory)/'new'/'preferences.json'
            old.write_text(json.dumps({'custom_text': 'my note', 'time_font_size': 120}), encoding='utf-8')
            store = PreferenceStore(new, old)
            settings = store.load()
            self.assertEqual(settings.custom_text, 'my note')
            store.save(settings)
            self.assertEqual(store.load(), settings)
            preview = PreferenceStore(new, old, preview=True)
            self.assertEqual(preview.load(), Preferences())
            preview.save(Preferences())
            self.assertEqual(store.load(), settings)
            self.assertTrue(old.exists())

    def test_bad_config(self):
        settings = Preferences.from_dict({'text_color': '#broken', 'time_font_size': 10000,
                                          'show_date': 'false', 'lang': 'other'})
        self.assertEqual(settings.text_color, '#F5F5F7')
        self.assertEqual(settings.time_font_size, 240)
        self.assertTrue(settings.show_date)
        self.assertEqual(Preferences.from_dict([]), Preferences())


if __name__ == '__main__':
    unittest.main()
