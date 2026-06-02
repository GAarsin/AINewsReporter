from __future__ import annotations

import os
import shutil
import sys
from pathlib import Path

PROCESS_DISPLAY_NAME = "NewsReporter"


def apply_process_identity() -> None:
    """Windows：控制台标题 + 尽量以 NewsReporter.exe 作为进程名（任务管理器）。"""
    if sys.platform == "win32":
        _set_console_title_windows()
        _reexec_as_news_reporter_exe_if_needed()
        _set_console_title_windows()
    else:
        _set_process_title_unix()


def _scripts_dir() -> Path | None:
    exe = Path(sys.executable).resolve()
    if exe.parent.name.lower() == "scripts":
        return exe.parent
    candidate = Path(sys.prefix) / "Scripts"
    if candidate.is_dir():
        return candidate
    return exe.parent if exe.is_file() else None


def _ensure_news_reporter_exe() -> Path | None:
    scripts = _scripts_dir()
    if scripts is None:
        return None
    python_exe = scripts / "python.exe"
    launcher = scripts / "NewsReporter.exe"
    if not python_exe.is_file():
        return launcher if launcher.is_file() else None
    try:
        if not launcher.exists() or launcher.stat().st_mtime < python_exe.stat().st_mtime:
            shutil.copy2(python_exe, launcher)
    except OSError:
        return launcher if launcher.is_file() else None
    return launcher if launcher.is_file() else None


def _reexec_as_news_reporter_exe_if_needed() -> None:
    current = Path(sys.executable).resolve()
    if current.stem.lower() == "newsreporter":
        return
    if current.name.lower() not in ("python.exe", "pythonw.exe"):
        return
    launcher = _ensure_news_reporter_exe()
    if launcher is None:
        return
    try:
        import subprocess

        creationflags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
        in_parent = os.environ.get("NEWS_REPORTER_LAUNCHED") == "1"
        if in_parent:
            return
        env = os.environ.copy()
        env["NEWS_REPORTER_LAUNCHED"] = "1"
        proc = subprocess.Popen(
            [str(launcher), *sys.argv],
            cwd=os.getcwd(),
            env=env,
            creationflags=creationflags,
        )
        raise SystemExit(proc.wait())
    except OSError:
        return


def _set_console_title_windows() -> None:
    try:
        import ctypes

        ctypes.windll.kernel32.SetConsoleTitleW(PROCESS_DISPLAY_NAME)
    except OSError:
        pass


def _set_process_title_unix() -> None:
    try:
        import setproctitle

        setproctitle.setproctitle(PROCESS_DISPLAY_NAME)
    except ImportError:
        pass
