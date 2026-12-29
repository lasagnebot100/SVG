"""Run sketches in separate, restartable processes (used by the local web server).

User code can loop forever or crash; a worker is killed and replaced after a timeout or when the user
presses “cancel”, so the server stays responsive. A process is kept alive between runs, so imports like
numpy are only paid once. With spare=True a second, already started process waits in the background:
after a cancel the next picture appears at once instead of after the 0.5–2 s a new Python needs.
"""
from __future__ import annotations

import gc
import multiprocessing as mp
import os
import threading

CANCELLED = "Abgebrochen"


def _loop(conn):
    from .. import bridge
    from . import runner  # noqa: F401  (load the sketch language before the first sketch arrives)
    gc.freeze()                                    # what is loaded now stays: no need to look through it again and again
    gc.set_threshold(100_000, 20, 50)              # a 3D picture makes hundreds of thousands of small objects
    while True:
        try:
            cmd, payload = conn.recv()
        except (EOFError, KeyboardInterrupt, OSError):
            return
        try:
            out = bridge.dispatch(cmd, payload)
        except Exception as exc:   # never let the worker die on user errors
            out = {"error": f"{type(exc).__name__}: {exc}"}
        conn.send(out)


class SketchWorker:
    def __init__(self, timeout: float = 30.0, spare: bool = False):
        self.timeout = timeout
        self.spare = spare
        self.lock = threading.Lock()               # one call at a time
        self.state = threading.Lock()              # guards the fields below
        self.ctx = mp.get_context("spawn")
        self.proc = None
        self.conn = None
        self.busy = False
        self.cancelled = False
        self.closed = False
        self._next = None                          # (process, connection) waiting to take over

    def _spawn(self):
        parent, child = self.ctx.Pipe()
        proc = self.ctx.Process(target=_loop, args=(child,), daemon=True)
        proc.start()
        child.close()
        return proc, parent

    def _prepare(self):
        """Start the spare process, away from the call that needs an answer."""
        new = self._spawn()
        with self.state:
            if not self.closed and self._next is None:
                self._next = new
                return
        new[0].kill()

    def _start(self):
        with self.state:
            ready, self._next = self._next, None
        if ready is None or not ready[0].is_alive():
            ready = self._spawn()
        with self.state:
            self.proc, self.conn = ready
        if self.spare:
            threading.Thread(target=self._prepare, daemon=True).start()

    def _restart(self):
        if self.proc is not None and self.proc.is_alive():
            self.proc.kill()
            self.proc.join(2)
        if not self.closed:
            self._start()

    def call(self, cmd: str, payload: dict, timeout: float | None = None) -> dict:
        with self.lock:
            if self.closed:
                return {"error": CANCELLED}
            if self.proc is None or not self.proc.is_alive():
                self._start()
            limit = timeout or self.timeout
            with self.state:
                self.busy, self.cancelled = True, False
            try:
                self.conn.send((cmd, payload))
                if not self.conn.poll(limit):
                    self._restart()
                    return {"error": f"Abgebrochen: Die Skizze lief länger als {limit:g} s (Endlosschleife?)."}
                return self.conn.recv()
            except (EOFError, BrokenPipeError, OSError):
                stopped = self.cancelled
                self._restart()
                if stopped:
                    return {"error": CANCELLED}
                return {"error": "Der Skizzen-Prozess ist abgestürzt (zu viel Speicher?) und wurde neu gestartet."}
            finally:
                with self.state:
                    self.busy = False

    def cancel(self) -> bool:
        """Stop what is running right now; False if nothing was."""
        with self.state:
            if not self.busy or self.proc is None:
                return False
            self.cancelled = True
            self.proc.kill()
            return True

    def renew(self):
        """The next call gets a fresh process, for example to see a newly installed package."""
        with self.state:
            procs = [self.proc, self._next[0] if self._next else None]
            self.cancelled, self._next = True, None
        for proc in procs:
            if proc is not None and proc.is_alive():
                proc.kill()
                proc.join(2)

    def close(self):
        with self.state:
            self.closed = True
            procs = [self.proc, self._next[0] if self._next else None]
            self._next = None
        for proc in procs:
            if proc is not None and proc.is_alive():
                proc.kill()


class WorkerPool:
    """A few workers side by side for everything that may take time away from the picture being edited:
    previews of variants, exports, comparisons. Each one starts when it is needed for the first time."""

    def __init__(self, size: int | None = None, timeout: float = 30.0):
        self.size = size or max(1, min(3, (os.cpu_count() or 2) - 1))
        self.timeout = timeout
        self.free = threading.Condition()
        self.idle: list[SketchWorker] = []
        self.workers: list[SketchWorker] = []

    def call(self, cmd: str, payload: dict, timeout: float | None = None) -> dict:
        with self.free:
            while not self.idle and len(self.workers) >= self.size:
                self.free.wait()
            if self.idle:
                worker = self.idle.pop()           # the one used last: its imports are warm
            else:
                worker = SketchWorker(self.timeout)
                self.workers.append(worker)
        try:
            return worker.call(cmd, payload, timeout)
        finally:
            with self.free:
                self.idle.append(worker)
                self.free.notify()

    def close(self):
        for worker in list(self.workers):
            worker.close()
