"""Runs a job on a machine, in a thread of its own.

States: bereit → verbinden → läuft ⇄ pausiert / stiftwechsel → fertig | gestoppt | fehler

Two rules: nothing moves before start() was called with the confirmation word of the job, and
stop() works in every state, from any thread. After a stop, go_home() (state heimfahrt) is a new request.
"""
from __future__ import annotations

import threading

from . import MachineError
from .drivers import Driver, Stopped, open_driver
from .job import Job, clock

ENDED = ("fertig", "gestoppt", "fehler")


class PlotRunner:
    def __init__(self, job: Job, port: str = "", mode: str = "alles", driver: Driver | None = None):
        """mode: "alles" draws the job, "rahmen" only moves around it with the pen up / the beam off,
        "stift" lowers the pen where it stands and lifts it again after resume(), to adjust its height."""
        if mode not in ("alles", "rahmen", "stift") or mode == "stift" and job.machine.tool != "stift":
            raise MachineError(f"Unbekannter Modus {mode!r}")
        self.job, self.port, self.mode = job, port, mode
        self.driver = driver
        self.state, self.message, self.layer = "bereit", "", 0
        self.stroke = 0                        # strokes of this pen that are finished
        self.changed = threading.Condition()
        self.resume_flag = threading.Event()
        self.stop_flag = threading.Event()
        self.thread: threading.Thread | None = None
        m = job.machine
        self._speeds = [job.speed(la) for la in job.layers]
        self.work = sum(la.draw_mm / v + la.travel_mm / m.travel_speed + 2 * m.pen_time * len(la.paths)
                        for la, v in zip(job.layers, self._speeds)) or 1.0
        self.done = 0.0
        self._speed = m.travel_speed

    @property
    def confirm_word(self) -> str:
        return "laser" if self.job.machine.tool == "laser" and self.mode == "alles" else "start"

    # ------------------------------------------------------------- the person's side
    def start(self, confirm: str):
        """The explicit start. confirm must be confirm_word, so that no program starts a machine by accident."""
        if confirm != self.confirm_word:
            raise MachineError(f"Nicht gestartet: Zum Starten ist die Bestätigung „{self.confirm_word}“ nötig")
        with self.changed:
            if self.state != "bereit":
                raise MachineError("Dieser Auftrag wurde schon gestartet")
            self.state = "verbinden"
        self.thread = threading.Thread(target=self._run, daemon=True, name="plotart-plot")
        self.thread.start()

    def pause(self):
        if self.state == "läuft" and self.driver:
            self.resume_flag.clear()
            self.driver.pause_flag.set()

    def resume(self):
        """After a pause or a pen change."""
        if self.state in ("pausiert", "stiftwechsel"):
            self.resume_flag.set()
        elif self.driver:                      # pause asked for, but not reached yet
            self.driver.pause_flag.clear()

    def stop(self):
        """Stop at once. The order matters: first the flag (nothing more is sent), then the stop command."""
        self.stop_flag.set()
        with self.changed:
            if self.state == "bereit":
                self.state = "gestoppt"
            d, active = self.driver, self.state not in ENDED
        if d and active:
            d.stop_flag.set()
            try:
                d.halt()
            except MachineError as exc:
                self.message = f"Der Stopp-Befehl kam nicht an: {exc}. Bitte das Gerät sofort am Schalter ausschalten!"
        self.resume_flag.set()

    def wait(self, timeout: float | None = None) -> bool:
        if self.thread:
            self.thread.join(timeout)
            return not self.thread.is_alive()
        return True

    def status(self) -> dict:
        part = 1.0 if self.state == "fertig" else min(1.0, self.done / self.work)
        d = self.driver
        left = self.job.seconds * (1 - part)
        return {"state": self.state, "message": self.message, "progress": round(part, 4),
                "seconds_left": round(left, 1), "time_left": clock(left), "layer": self.layer,
                "layer_name": self.job.layers[self.layer].name, "color": self.job.layers[self.layer].color,
                "pen": self.job.layers[self.layer].number, "line": self.next_line(),
                "position": [round(c, 2) for c in d.pos] if d else None, "machine": self.job.machine.key,
                "version": d.version if d else "", "confirm": self.confirm_word, "mode": self.mode}

    def next_line(self) -> int:
        """Number of the line at which a new job could go on (first_line), counted from 1."""
        la = self.job.layers[self.layer]
        return min(self.stroke, len(la.paths) - 1) + la.first + 1

    # ------------------------------------------------------------- the thread
    def _set(self, state: str, message: str = ""):
        with self.changed:
            self.state, self.message = state, message
            self.changed.notify_all()

    def _hold(self, state: str, message: str):
        """Wait for resume(); raises Stopped on stop()."""
        self.resume_flag.clear()
        if self.stop_flag.is_set():
            raise Stopped
        self._set(state, message)
        self.resume_flag.wait()
        if self.stop_flag.is_set():
            raise Stopped
        self.driver.pause_flag.clear()
        self._set("läuft")

    def _progress(self, mm, x, y):
        self.done += mm / self._speed

    def _run(self):
        try:
            if self.driver is None:
                self.driver = open_driver(self.job, self.port)
            d = self.driver
            d.on_pause = lambda: self._hold("pausiert", "Pause")
            d.on_progress = self._progress
            if self.stop_flag.is_set():        # stop was pressed while the port was being opened
                d.stop_flag.set()
                raise Stopped
            d.connect()
            self._set("läuft", " ".join(d.notes))
            d.prepare()
            if self.mode == "rahmen":
                self._frame(d)
            elif self.mode == "stift":
                self._try_pen(d)
            else:
                self._draw(d)
            d.finish()
            self._set("fertig")
        except Stopped:
            self._set("gestoppt", self._clean_up() or self.message)
        except MachineError as exc:
            self._fail(str(exc))
        except Exception as exc:               # noqa: BLE001 – whatever happens, the machine must come to rest
            self._fail(f"{type(exc).__name__}: {exc}")
        finally:
            if self.driver and self.state != "gestoppt":        # after a stop go_home() may still be wanted
                self.driver.close()

    def _fail(self, text: str):
        d = self.driver
        started = self.state in ("läuft", "pausiert", "stiftwechsel")
        if d and started:
            d.stop_flag.set()
            try:
                d.halt()
            except MachineError:
                pass
            hint = self._clean_up()
            text += f" – {hint}" if hint else " – Bitte prüfen, ob das Gerät steht, und es sonst am Schalter ausschalten!"
        self._set("fehler", text)

    def _clean_up(self) -> str:
        d = self.driver
        if d is None or self.state == "verbinden":
            return "Es wurde nichts bewegt."
        try:
            return d.after_halt()
        except (MachineError, Stopped, OSError):
            return ""

    def _draw(self, d: Driver):
        job, m = self.job, self.job.machine
        for i, la in enumerate(job.layers):
            self.layer, self.stroke = i, 0
            if i and m.tool == "stift" and la.change:
                d.settle()
                self._hold("stiftwechsel", f"Bitte {la.name} ({la.color}) einsetzen")
            d.begin_layer(la)
            pos = job.zero
            for draws, pts in job.moves(la):
                self._speed = self._speeds[i] if draws else m.travel_speed
                if draws:
                    d.pen(True)
                d.follow(pts, la, draws)
                if draws:
                    d.pen(False)
                    self.done += 2 * m.pen_time
                    self.stroke += 1
                pos = pts[-1]
            d.end_layer()
            self._speed = m.travel_speed
            d.follow([pos, job.zero], la, False)

    def _try_pen(self, d: Driver):
        d.begin_layer(self.job.layers[0])
        d.pen(True)
        d.settle()
        self._hold("pausiert", "Der Stift ist unten. Jetzt im Halter so festschrauben, dass die Spitze das Papier gerade berührt.")
        d.pen(False)

    def _frame(self, d: Driver):
        x0, y0, x1, y1 = self.job.bounds()
        way = [self.job.zero, (x0, y0), (x1, y0), (x1, y1), (x0, y1), (x0, y0), self.job.zero]
        self.work = max(1e-6, sum(((a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2) ** 0.5
                                  for a, b in zip(way, way[1:])) / self._speed)
        d.follow(way, self.job.layers[0], False)

    def go_home(self) -> bool:
        """After a stop, only on the person's request: back to the zero point, pen up."""
        d = self.driver
        if self.state != "gestoppt" or d is None or self.message.startswith("Der Stopp-Befehl"):
            return False
        d.stop_flag.clear()
        d.pause_flag.clear()
        self.stop_flag.clear()
        self._set("heimfahrt", "Fährt zum Nullpunkt zurück")       # not an end state: stop() works here, too
        message = ""
        try:
            home = d.go_home(self.job.layers[self.layer])
            message = "Der Kopf steht wieder am Nullpunkt." if home else ""
            return home
        except Stopped:
            message = d.after_halt()
            return False
        except MachineError as exc:
            message = str(exc)
            return False
        finally:
            self._set("gestoppt", message)
            self.close()

    def close(self):
        if self.driver:
            self.driver.close()
