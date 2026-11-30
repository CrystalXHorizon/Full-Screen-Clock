"""Build with a deterministic DLL search path, independent of host tool suites."""
import os
from pathlib import Path
import sys

root = Path(__file__).resolve().parents[1]
windows = Path(os.environ['SystemRoot'])
os.environ['PATH'] = os.pathsep.join(map(str, (
    Path(sys.base_prefix), Path(sys.base_prefix)/'DLLs',
    windows/'System32', windows,
)))
os.environ['PYINSTALLER_CONFIG_DIR'] = str(root/'build'/'cache')
from PyInstaller.__main__ import run
run(sys.argv[1:])
