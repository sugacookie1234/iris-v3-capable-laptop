"""Absolute-file launcher used by the optional Windows login registration."""
from iris.local_temp import keep_temp_local

keep_temp_local()

from iris.desktop.app import main  # noqa: E402

if __name__ == '__main__':
    raise SystemExit(main())
