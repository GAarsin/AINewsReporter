from __future__ import annotations

import atexit
import os
import sys
from pathlib import Path

LOCK_FILE = Path(__file__).resolve().parent.parent / ".daemon.lock"


class DaemonLock:
    """进程级单实例锁，防止多个 --daemon 同时运行。"""

    def __init__(self) -> None:
        self._file = None
        self._released = False

    def acquire(self) -> tuple[bool, str]:
        LOCK_FILE.parent.mkdir(parents=True, exist_ok=True)
        self._file = open(LOCK_FILE, "a+b")
        try:
            self._lock_nonblocking()
        except OSError:
            hint = _lock_busy_message()
            self._file.close()
            self._file = None
            return False, hint

        self._file.seek(0)
        self._file.truncate()
        self._file.write(str(os.getpid()).encode())
        self._file.flush()
        atexit.register(self.release)
        return True, ""

    def release(self) -> None:
        if self._released or self._file is None:
            return
        self._released = True
        try:
            self._unlock()
        except OSError:
            pass
        try:
            self._file.close()
        except OSError:
            pass
        self._file = None
        try:
            LOCK_FILE.unlink(missing_ok=True)
        except OSError:
            pass

    def _lock_nonblocking(self) -> None:
        if sys.platform == "win32":
            import msvcrt

            self._file.seek(0)
            msvcrt.locking(self._file.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl

            fcntl.flock(self._file.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)

    def _unlock(self) -> None:
        if sys.platform == "win32":
            import msvcrt

            self._file.seek(0)
            msvcrt.locking(self._file.fileno(), msvcrt.LK_UNLCK, 1)
        else:
            import fcntl

            fcntl.flock(self._file.fileno(), fcntl.LOCK_UN)


def _lock_busy_message() -> str:
    try:
        raw = LOCK_FILE.read_text(encoding="utf-8", errors="ignore").strip()
        pid = int(raw)
        if _pid_alive(pid):
            return (
                f"已有守护进程在运行 (PID {pid})。"
                "请先结束该进程或关闭 run-daemon 窗口后再启动。"
            )
    except (ValueError, OSError):
        pass
    return "已有守护进程在运行（锁文件被占用）。请关闭另一份 run.bat --daemon 后再试。"


def _pid_alive(pid: int) -> bool:
    if pid <= 0:
        return False
    if sys.platform == "win32":
        import ctypes

        PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
        handle = ctypes.windll.kernel32.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, False, pid)
        if handle:
            ctypes.windll.kernel32.CloseHandle(handle)
            return True
        return False
    try:
        os.kill(pid, 0)
        return True
    except OSError:
        return False
