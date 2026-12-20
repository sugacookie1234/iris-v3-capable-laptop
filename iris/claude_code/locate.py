"""Find the Claude Code command-line program (claude.exe).

The Claude desktop app bundles it, but as a packaged (MSIX) app its AppData is redirected: the
real files live under %LOCALAPPDATA%\\Packages\\AnthropicPBC.Claude_*\\LocalCache\\Roaming\\Claude,
not %APPDATA%\\Claude, so ordinary programs must look there. The versioned folder changes on app
updates, so the newest version is chosen each time.
"""
from __future__ import annotations

import os
from pathlib import Path
import re
import shutil


def _version(path: Path) -> tuple[int, ...]:
    for part in reversed(path.parts):
        if re.fullmatch(r"\d+(?:\.\d+)+", part):
            return tuple(int(piece) for piece in part.split("."))
    return ()


def candidates(environment=os.environ) -> list[Path]:
    found: list[Path] = []
    local = Path(environment.get("LOCALAPPDATA", ""))
    roaming = Path(environment.get("APPDATA", ""))
    if str(local):
        for package in sorted(local.glob("Packages/AnthropicPBC.Claude_*")):
            found += list(package.glob("LocalCache/Roaming/Claude/claude-code/*/*/claude.exe"))
    if str(roaming):
        found += list(roaming.glob("Claude/claude-code/*/*/claude.exe"))
    return sorted({path for path in found if path.is_file()}, key=_version, reverse=True)


def find_claude(environment=os.environ) -> str | None:
    """IRIS_CLAUDE_EXE wins; then the newest bundled copy; then `claude` on PATH."""
    explicit = str(environment.get("IRIS_CLAUDE_EXE", "") or "").strip()
    if explicit:
        return explicit if Path(explicit).is_file() else None
    found = candidates(environment)
    if found:
        return str(found[0])
    return shutil.which("claude")
