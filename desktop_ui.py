"""Native-resolution Windows setup and reusable, keyboard-accessible controls."""

import sys
import tkinter as tk
from tkinter import font as tkfont


def enable_high_dpi() -> None:
    """Opt out of Windows bitmap stretching before the first Tk window exists."""
    if sys.platform != 'win32':
        return
    import ctypes
    try:
        # Per-monitor v2, available on Windows 10 Creators Update and newer.
        ctypes.windll.user32.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4))
    except (AttributeError, OSError):
        try:
            ctypes.windll.shcore.SetProcessDpiAwareness(2)
        except (AttributeError, OSError):
            ctypes.windll.user32.SetProcessDPIAware()


class RoundedButton(tk.Canvas):
    """A rounded Canvas control with hover, focus and normal button semantics."""

    def __init__(self, parent, text, command, *, surface, background, foreground,
                 hover, disabled, font=('Segoe UI', 10), padx=16, pady=10):
        self.label = text
        self.command = command
        self.fill = background
        self.ink = foreground
        self.hover = hover
        self.disabled_ink = disabled
        self.button_state = 'normal'
        self.font = tkfont.Font(master=parent, font=font)
        self.padx, self.pady = padx, pady
        self.hovered = False
        self.focused = False
        super().__init__(parent, background=surface, highlightthickness=0,
                         bd=0, takefocus=True, cursor='hand2')
        self.bind('<Enter>', lambda _: self._hover(True))
        self.bind('<Leave>', lambda _: self._hover(False))
        self.bind('<ButtonRelease-1>', self._click)
        self.bind('<space>', lambda _: self.invoke())
        self.bind('<Return>', lambda _: self.invoke())
        self.bind('<FocusIn>', lambda _: self._focus(True))
        self.bind('<FocusOut>', lambda _: self._focus(False))
        self._draw()

    def _hover(self, value):
        self.hovered = value
        self._draw()

    def _focus(self, value):
        self.focused = value
        self._draw()

    def _click(self, event):
        if 0 <= event.x <= self.winfo_width() and 0 <= event.y <= self.winfo_height():
            self.focus_set()
            self.invoke()

    def invoke(self):
        if self.button_state != 'disabled':
            return self.command()

    def configure(self, cnf=None, **kwargs):
        # The app updates these properties just like it would on a Tk Button.
        for key, attribute in (('text', 'label'), ('bg', 'fill'),
                               ('fg', 'ink'), ('state', 'button_state')):
            if key in kwargs:
                setattr(self, attribute, kwargs.pop(key))
        if cnf or kwargs:
            super().configure(cnf, **kwargs)
        if hasattr(self, 'font'):
            self._draw()

    config = configure

    def _draw(self):
        width = self.font.measure(self.label) + self.padx * 2
        height = self.font.metrics('linespace') + self.pady * 2
        super().configure(width=width, height=height,
                          takefocus=self.button_state != 'disabled')
        self.delete('all')
        radius = min(12, height / 3)
        fill = self.hover if self.hovered and self.button_state != 'disabled' else self.fill
        self.create_polygon(
            radius, 1, width-radius, 1, width-1, 1, width-1, radius,
            width-1, height-radius, width-1, height-1, width-radius, height-1,
            radius, height-1, 1, height-1, 1, height-radius, 1, radius, 1, 1,
            smooth=True, splinesteps=24, fill=fill,
            outline=self.ink if self.focused else fill)
        self.create_text(width/2, height/2, text=self.label, font=self.font,
                         fill=self.disabled_ink if self.button_state == 'disabled' else self.ink)
