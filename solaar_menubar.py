#!/usr/bin/env python3
import fcntl
import os
import signal
import subprocess
import sys
import tempfile
import threading

import rumps

HERE = os.path.dirname(os.path.abspath(__file__))
SOLAAR = [os.path.join(HERE, "bin", "solaar")]

# 防重複啟動:獨佔文件鎖,進程結束時內核自動釋放
_lock_fd = open(os.path.join(tempfile.gettempdir(), "solaar_menubar.lock"), "w")
try:
    fcntl.flock(_lock_fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
except BlockingIOError:
    sys.exit(0)


class SolaarApp(rumps.App):
    def __init__(self):
        super().__init__("Solaar", quit_button="結束")
        self._proc = None
        self.menu = [
            rumps.MenuItem("開啟 Solaar 視窗", callback=self.open_solaar),
            rumps.MenuItem("關閉 Solaar 視窗", callback=self.close_solaar),
        ]
        self._schedule_periodic_restart()

    def _schedule_periodic_restart(self):
        # 每 24h 主動退出,由 launchd KeepAlive 拉起新進程,釋放累積內存。
        # 用 threading.Timer 而非 rumps.timer:後者首次 fire 在啟動瞬間。
        t = threading.Timer(86400, lambda: os.kill(os.getpid(), signal.SIGTERM))
        t.daemon = True
        t.start()

    def open_solaar(self, _):
        if self._proc and self._proc.poll() is None:
            return
        log = open("/tmp/solaar.log", "w")
        self._proc = subprocess.Popen(SOLAAR + ["-w", "show"], stdout=log, stderr=log)

    def close_solaar(self, _):
        if self._proc and self._proc.poll() is None:
            self._proc.terminate()
            try:
                self._proc.wait(timeout=3)
            except subprocess.TimeoutExpired:
                self._proc.kill()
        self._proc = None


if __name__ == "__main__":
    SolaarApp().run()
