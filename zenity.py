"""Implements a waiting dialog using zenity"""

import os
import subprocess
import threading
import time


class ZenityWaitDialog:
    """Implements a waiting dialog using zenity"""

    # Fixes that have nothing left to install return within a moment. A dialog
    # for those is only a flicker, and a window that is mapped and destroyed in
    # the same instant can stay behind as a dead entry in the window manager's
    # window list (openbox with tint2 shows it as an "Untitled" task that cannot
    # be closed). So the dialog only comes up once the fixes have been running
    # for SHOW_DELAY seconds, and one that came up stays for at least MIN_SHOWN
    # seconds before it is closed.
    SHOW_DELAY = 1.0
    MIN_SHOWN = 1.0

    def __init__(self, zenity_bin: str) -> None:
        """Initialize zenity dialog

        :param text: the message displayed in the dialog window
        :type text: str

        :param title: the title of the dialog window
        :type title: str
        """
        self._zenity = zenity_bin
        self._proc: subprocess.Popen | None = None
        self._proc_started = 0.0
        self._lock = threading.Lock()
        self._stop_evt = threading.Event()
        self._thread: threading.Thread | None = None

    def _make_env(self) -> dict[str, str] | None:
        env = os.environ.copy()
        env['GTK_CSD'] = '1'

        # Only try GUI if we actually have a display
        if not env.get('DISPLAY') and not env.get('WAYLAND_DISPLAY'):
            return None

        return env

    def _start_one(self, text: str, title: str) -> subprocess.Popen | None:
        env = self._make_env()
        if not env:
            return None  # no display; skip

        cmd = [
            self._zenity,
            '--progress',
            '--pulsate',
            '--no-cancel',
            '--auto-close',
            '--text=' + text,
            '--title=' + title,
        ]

        proc = subprocess.Popen(
            cmd,
            stdin=subprocess.PIPE,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            env=env,
        )

        return proc

    def start(self, *, text: str, title: str = 'ProtonFixes') -> None:
        """Show the wait dialog once the work has been running for SHOW_DELAY"""

        def _watch() -> None:
            # Nothing is shown when stop() comes first
            if self._stop_evt.wait(self.SHOW_DELAY):
                return

            while True:
                # stop() takes this lock after setting the event, so no dialog
                # can be started behind its back
                with self._lock:
                    if self._stop_evt.is_set():
                        return
                    # (Re)start the dialog when it is not running, e.g. closed
                    if self._proc is None or self._proc.poll() is not None:
                        try:
                            self._proc = self._start_one(text, title)
                        except OSError:
                            self._proc = None
                        if not self._proc:
                            return  # no display or no zenity; skip
                        self._proc_started = time.monotonic()
                if self._stop_evt.wait(0.25):
                    return

        self._thread = threading.Thread(target=_watch, daemon=True)
        self._thread.start()

    def stop(self) -> None:
        """Hide the wait dialog"""
        self._stop_evt.set()

        with self._lock:
            proc = self._proc
            started = self._proc_started

        if proc and proc.poll() is None:
            # Do not close a dialog that only just came up, see MIN_SHOWN
            remaining = self.MIN_SHOWN - (time.monotonic() - started)
            if remaining > 0:
                time.sleep(remaining)

            # Ask zenity to finish (so it auto-closes without showing OK)
            try:
                if proc.stdin:
                    proc.stdin.write(b'100\n')
                    proc.stdin.flush()
                    proc.stdin.close()
            except Exception:
                pass

            # Give it a moment to exit cleanly
            try:
                proc.wait(timeout=1.0)
            except Exception:
                # Fallback: kill it
                try:
                    proc.terminate()
                except Exception:
                    pass

        if self._thread:
            self._thread.join(timeout=1.0)


__all__ = ['ZenityWaitDialog']
