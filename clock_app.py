"""Launch Moment, the Qt edition of Full-Screen-Clock."""
import sys

if __name__ == '__main__':
    try:
        from qt_clock import main
        main()
    except Exception:
        if '--smoke-test' in sys.argv:
            sys.exit(1)
        raise
