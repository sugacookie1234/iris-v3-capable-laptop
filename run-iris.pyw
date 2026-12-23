"""Absolute-file launcher used by the optional Windows login registration.

Runs IRIS under a small supervisor that restarts it after a crash (never after you close it).
Set IRIS_AUTO_RESTART=0 to run it once without restarts.
"""
from iris.local_temp import keep_temp_local, persistent_caches

keep_temp_local()
persistent_caches()

from iris.desktop.supervisor import supervise  # noqa: E402

if __name__ == '__main__':
    raise SystemExit(supervise())
