import unittest
from clock_core import TimerModel
import test_qt_ui as ui
from qt_modes import PomodoroDialog


class PomodoroTests(unittest.TestCase):
    def test_four_work_sessions_then_long_break(self):
        now = [0]
        model = TimerModel(monotonic=lambda: now[0])
        model.set_mode('pomodoro')
        for count in range(1, 5):
            self.assertEqual(model.phase, 'work')
            model.toggle()
            now[0] += 1500
            self.assertTrue(model.tick())
            self.assertFalse(model.tick())
            self.assertEqual(model.completed, count)
            self.assertFalse(model.running)
            model.toggle()
            self.assertEqual(model.phase, 'long' if count == 4 else 'short')
            now[0] += model.duration
            self.assertTrue(model.tick())
            model.next_phase()
        self.assertEqual(model.completed, 4)
        self.assertEqual(model.phase, 'work')

    def test_plan_validation_and_reset(self):
        model = TimerModel()
        model.set_mode('pomodoro')
        model.configure_pomodoro(40, 8, 20, 3)
        self.assertEqual(model.duration, 2400)
        with self.assertRaises(ValueError):
            model.configure_pomodoro(0, 8, 20, 3)
        self.assertEqual(model.duration, 2400)


class ModeUITests(unittest.TestCase):
    setUp = ui.UITests.setUp
    tearDown = ui.UITests.tearDown
    def test_pomodoro_plan_and_floating_share_state(self):
        self.window.change_mode('pomodoro')
        dialog = PomodoroDialog(self.window)
        self.assertEqual(dialog.values(), (25, 5, 15, 4))
        dialog.deleteLater()
        self.window.model.toggle()
        started = self.window.model.started_at
        self.window.show_floating()
        ui.APP.processEvents()
        self.assertTrue(self.window.floating.isVisible())
        self.assertFalse(self.window.isVisible())
        self.window.restore_floating()
        self.assertTrue(self.window.isVisible())
        self.assertEqual(self.window.model.started_at, started)
        self.window.show_floating()
        self.window.floating.close()
        self.assertTrue(self.window.isVisible())
        self.assertTrue(self.window.model.running)
