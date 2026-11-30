# Third-party software

Moment's application source is MIT licensed; see LICENSE.

This distribution uses unmodified PySide6 Essentials 6.11.2, Shiboken6 6.11.2,
and the Qt 6.11.2 shared libraries shipped with those wheels. The Qt libraries
are dynamically loaded, including when extracted by the single-file launcher.
The applicable LGPL v3 and GPL v3 license texts accompany this application.

- Qt source: https://code.qt.io/cgit/qt/qtbase.git/?h=v6.11.2
- Qt SVG source: https://code.qt.io/cgit/qt/qtsvg.git/?h=v6.11.2
- PySide/Shiboken source: https://code.qt.io/cgit/pyside/pyside-setup.git/?h=v6.11.2
- Qt third-party notices: https://doc.qt.io/qt-6/licenses-used-in-qt.html
- PySide license information: https://doc.qt.io/qtforpython-6/licenses.html
- Python 3.12: https://docs.python.org/3.12/license.html
- PyInstaller bootloader: https://pyinstaller.org/en/stable/license.html

Source and build instructions are provided in this repository. You may rebuild
the application with modified compatible Qt/PySide libraries. No restriction
on reverse engineering for debugging modifications to LGPL libraries is added
by this application. Fonts are loaded from Windows and are not redistributed.

The lyrics feature uses [PyWinRT](https://github.com/pywinrt/pywinrt) under the MIT license (see `licenses/PyWinRT.txt`). Its approach was informed by the [Lyricify compatibility guide](https://docs.lyricify.app/lyricify-fusion/app-faq/netease-cloud-music/) and [TaskbarLyrics](https://github.com/ANYNC/TaskbarLyrics). Online lyrics are served by NetEase Cloud Music and [LRCLIB](https://lrclib.net/docs). No lyrics are bundled.
