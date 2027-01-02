"""Keep IRIS scratch files beside the installation instead of the system temp folder.

Voice clips, pilot scratch folders and backup staging use Python's tempfile.
Pointing TEMP/TMP (and model/package caches) at `.local` keeps them on the drive
that holds IRIS, so a small system drive does not fill up.
"""
from __future__ import annotations

import os
from pathlib import Path
import tempfile

ROOT = Path(__file__).resolve().parents[1]


def keep_temp_local(root: Path = ROOT) -> Path:
    """Route temp and cache directories under `root/.local`; returns the temp folder."""
    local = Path(root) / '.local'
    temp = local / 'tmp'
    temp.mkdir(parents=True, exist_ok=True)
    os.environ['TEMP'] = os.environ['TMP'] = str(temp)
    os.environ.setdefault('HF_HOME', str(local / 'huggingface'))
    os.environ.setdefault('PIP_CACHE_DIR', str(local / 'pip-cache'))
    tempfile.tempdir = None  # re-read TEMP on the next gettempdir() call
    return temp


def persistent_caches(root: Path = ROOT) -> None:
    """Enable on-disk caches under `.local`. Called only by real launches (`__main__`),
    never by code that tests import, so test runs cannot write to the owner's data."""
    os.environ.setdefault('IRIS_EMBEDDING_CACHE', str(Path(root) / '.local' / 'note_embeddings.sqlite3'))
    # numpy's maths library reserves about 30 MB for each processor thread as it loads; IRIS only needs one.
    os.environ.setdefault('OPENBLAS_NUM_THREADS', '1')
