"""Serial protocols: EiBotBoard (AxiDraw), GRBL 1.1 and DrawCore (iDraw, derived from GRBL).

Sources: EBB command set https://evil-mad.github.io/EggBot/ebb.html, GRBL 1.1
https://github.com/gnea/grbl/tree/master/doc/markdown. Own implementation.

A driver never moves anything by itself: connect() only asks questions. halt() may be called from
another thread at any time; it writes the stop command past the running job.
"""
from __future__ import annotations

import math
import re
import threading
import time

from . import MachineError, gcode
from .job import Job
from .motion import Plan, brake, clean
from .profiles import EBB_STEPS_PER_MM

USB_NAMES = {(0x04D8, 0xFD92): "ebb", (0x1A86, 0x7523): "drawcore", (0x1A86, 0x8040): "drawcore"}


class Stopped(Exception):
    """The person pressed stop (raised inside the job thread)."""


# ---------------------------------------------------------------------------- serial ports
def _pyserial():
    try:
        import serial
        import serial.tools.list_ports
        return serial
    except ImportError:
        raise MachineError("Zum Ansteuern von Geräten wird pyserial gebraucht: pip install pyserial") from None


def list_ports() -> list[dict]:
    """Serial ports with a guess what is connected. Opens nothing."""
    out = []
    for p in _pyserial().tools.list_ports.comports():
        out.append({"port": p.device, "name": p.description or p.device, "protocol": USB_NAMES.get((p.vid, p.pid))})
    return out


def find_port(protocol: str) -> str:
    """The only port that fits the protocol; asks for an explicit choice otherwise."""
    ports = list_ports()
    fits = [p for p in ports if p["protocol"] == protocol]
    if len(fits) == 1:
        return fits[0]["port"]
    seen = ", ".join(f"{p['port']} ({p['name']})" for p in ports) or "keiner"
    raise MachineError("Kein eindeutiger Anschluss gefunden. Bitte den Anschluss angeben, z. B. COM3. "
                       f"Vorhanden: {seen}")


class SerialLink:
    """A real serial port. The virtual boards offer the same methods."""

    def __init__(self, port: str, baud: int):
        serial = _pyserial()
        try:
            self.s = serial.Serial(port, baud, timeout=0.02, write_timeout=2)
        except (serial.SerialException, ValueError, OSError) as exc:
            raise MachineError(f"Anschluss {port} lässt sich nicht öffnen: {exc}. Läuft noch ein anderes "
                               "Programm, das das Gerät benutzt?") from None
        self.error = (serial.SerialException, OSError)

    def write(self, data: bytes):
        self.s.write(data)

    def read(self) -> bytes:
        """What has arrived; waits at most a few milliseconds."""
        return self.s.read(max(1, self.s.in_waiting))

    def close(self):
        self.s.close()


# ---------------------------------------------------------------------------- common part
class Driver:
    """Common to all boards: lines in, lines out, stop flag, pause at a clean spot."""

    end = b"\n"

    def __init__(self, link, job: Job):
        self.link, self.job, self.m = link, job, job.machine
        self.stop_flag = threading.Event()
        self.pause_flag = threading.Event()
        self.write_lock = threading.Lock()
        self.buffer = b""
        self.version = ""
        self.layer = None                      # whose pen height counts
        self.pos = job.zero                    # last known position on the paper
        self.on_pause = None                   # set by the runner: blocks until resume, raises Stopped
        self.on_progress = None                # set by the runner: (mm drawn or travelled, x, y)
        self.notes: list[str] = []             # hints for the person, found while connecting
        self.now = getattr(link, "now", time.monotonic)      # simulated boards bring their own clock
        self.sleep = getattr(link, "sleep", time.sleep)

    # ------------------------------------------------------------- bytes
    def write(self, data: bytes, force: bool = False):
        """After a stop request nothing reaches the machine any more, except with force."""
        try:
            with self.write_lock:
                if self.stop_flag.is_set() and not force:
                    raise Stopped
                self.link.write(data)
        except Stopped:
            raise
        except Exception as exc:              # noqa: BLE001 – pyserial raises different types per system
            raise MachineError(f"Verbindung zum Gerät verloren: {exc}") from None

    def readline(self, timeout: float, stoppable: bool = True) -> str:
        """Next non-empty line. Raises Stopped as soon as stop is requested."""
        until = self.now() + timeout
        while True:
            m = re.search(rb"[\r\n]+", self.buffer)
            if m:
                line, self.buffer = self.buffer[:m.start()], self.buffer[m.end():]
                if line.strip():
                    return line.decode("ascii", "replace").strip()
                continue
            if stoppable and self.stop_flag.is_set():
                raise Stopped
            if self.now() > until:
                raise MachineError("Das Gerät antwortet nicht. Bitte Kabel, Strom und Anschluss prüfen")
            try:
                self.buffer += self.link.read()
            except Exception as exc:          # noqa: BLE001
                raise MachineError(f"Verbindung zum Gerät verloren: {exc}") from None

    def drain(self, seconds: float):
        """Throw away what is still coming in."""
        until = self.now() + seconds
        while self.now() < until:
            self.link.read()
        self.buffer = b""

    def check_stop(self):
        if self.stop_flag.is_set():
            raise Stopped

    def progress(self, mm: float, x: float, y: float):
        self.pos = (x, y)
        if self.on_progress:
            self.on_progress(mm, x, y)

    def close(self):
        try:
            self.link.close()
        except Exception:                     # noqa: BLE001 – closing must never fail
            pass

    # ------------------------------------------------------------- each board does its own
    def connect(self):
        """Ask who is there. Must not move anything."""
        raise NotImplementedError

    def prepare(self):
        """After the start: motors on, tool up / off."""
        raise NotImplementedError

    def pen(self, down: bool):
        raise NotImplementedError

    def begin_layer(self, layer):
        self.layer = layer

    def end_layer(self):
        pass

    def follow(self, points, layer, draws: bool):
        """Travel or draw along the points; returns when the board has accepted everything."""
        raise NotImplementedError

    def go_home(self, layer) -> bool:
        """After a stop: back to the zero point with the tool up. False = the position is unknown."""
        return False

    def settle(self):
        """Wait until the machine stands still, before the person reaches in to change the pen."""
        raise NotImplementedError

    def finish(self):
        """Wait until everything is done, motors free, beam off."""
        raise NotImplementedError

    def halt(self):
        """Stop now (any thread)."""
        raise NotImplementedError

    def after_halt(self) -> str:
        """Clean up after halt() in the job thread; returns a hint for the person."""
        raise NotImplementedError


# ---------------------------------------------------------------------------- AxiDraw
class EBBDriver(Driver):
    """EiBotBoard: moves are given in motor steps and milliseconds, so the speed planning happens here.

    Motor 1 turns with x + y, motor 2 with x − y. Pieces of at most 40 ms keep the stop command quick:
    the board reads it once the piece in front of it is done.
    """

    SLICE, LEAST = 0.040, 0.008
    SERVO_MIN, SERVO_MAX = 9855, 27831       # 0 % and 100 % pen height, in units of 1/12 µs

    def __init__(self, link, job):
        super().__init__(link, job)
        self.steps = (0, 0)

    def command(self, text: str, timeout: float = 5.0, stoppable: bool = True):
        self.write(text.encode("ascii") + b"\r", force=not stoppable)
        while True:
            line = self.readline(timeout, stoppable)
            if "Err:" in line:
                raise MachineError(f"Die Platine meldet einen Fehler bei „{text}“: {line}")
            if line == "OK":
                return

    def query(self, text: str, stoppable: bool = True) -> str:
        """A question whose answer is one line (without waiting for a possible OK)."""
        self.write(text.encode("ascii") + b"\r", force=not stoppable)
        return self.readline(2.0, stoppable)

    def connect(self):
        self.drain(0.1)
        self.version = self.query("V")
        if "EBB" not in self.version:
            raise MachineError(f"Am Anschluss meldet sich keine AxiDraw-Platine (Antwort: {self.version[:60]!r})")
        m = re.search(r"(\d+)\.(\d+)\.(\d+)", self.version)
        if not m or tuple(map(int, m.groups())) < (2, 4, 3):
            raise MachineError("Die Firmware der AxiDraw-Platine ist zu alt (mindestens 2.4.3): " + self.version)
        self.drain(0.05)
        volt = re.search(r"\d+,(\d+)", self.query("QC"))
        self.drain(0.05)
        if volt and int(volt.group(1)) < 250:                    # the USB plug alone cannot move the motors
            self.notes.append("Das Netzteil der AxiDraw scheint nicht angesteckt zu sein.")

    def _servo(self, percent: float) -> int:
        return round(self.SERVO_MIN + (self.SERVO_MAX - self.SERVO_MIN) * percent / 100)

    def prepare(self):
        self.command(f"SC,4,{self._servo(self.m.pen_up)}")
        self.command(f"SC,5,{self._servo(self.m.pen_down)}")
        rate = max(1, round((self.SERVO_MAX - self.SERVO_MIN) * 0.24 / 200 * 75))      # a moderate speed
        self.command(f"SC,11,{rate}")
        self.command(f"SC,12,{rate}")
        self.pen(False)
        self.command("EM,1,1")                                   # 1/16 steps; also sets the step counters to zero
        self.steps, self.pos = (0, 0), self.job.zero

    def begin_layer(self, layer):
        if self.job.down(layer) != self.job.down(self.layer):
            self.command(f"SC,5,{self._servo(self.job.down(layer))}")
        self.layer = layer

    def pen(self, down: bool, stoppable: bool = True):
        self.command(f"SP,{0 if down else 1},{max(1, round(self.m.pen_time * 1000))}", stoppable=stoppable)

    def _run(self, plan: Plan):
        """Send a plan slice by slice; returns the time in the plan at which a pause was asked for, or None."""
        t0 = s0 = 0.0
        for t in plan.slices(self.SLICE, self.LEAST):
            self.check_stop()
            x, y, _v = plan.at(t)
            m1, m2 = round((x + y) * EBB_STEPS_PER_MM), round((x - y) * EBB_STEPS_PER_MM)
            d1, d2 = m1 - self.steps[0], m2 - self.steps[1]
            if d1 or d2:
                # rounding to whole milliseconds must not exceed the step rate of the board
                ms = max(1, round((t - t0) * 1000), math.ceil(max(abs(d1), abs(d2)) / 24.9))
                self.command(f"SM,{ms},{d1},{d2}")
                self.steps = (m1, m2)
                t0 = t
            s = plan.distance(t)[0]
            self.progress(s - s0, x, y)
            s0 = s
            if self.pause_flag.is_set() and t < plan.seconds:
                return t
        return None

    def follow(self, points, layer, draws):
        speed = self.job.speed(layer) if draws else self.m.travel_speed
        rest = clean(points)
        while len(rest) > 1:
            plan = Plan(rest, speed, self.m.accel)
            t = self._run(plan)
            if t is None:
                return
            v = plan.at(t)[2]
            stop_part, rest = brake(plan.split(t)[1], v, self.m.accel)
            if len(stop_part) > 1:
                flag, self.pause_flag = self.pause_flag, threading.Event()    # the braking itself is not paused
                try:
                    self._run(Plan(stop_part, max(v, 0.1), self.m.accel, v0=v))
                finally:
                    self.pause_flag = flag
            if draws:
                self.pen(False)
            self.settle()
            self.on_pause()
            if draws and len(rest) > 1:
                self.pen(True)

    def _idle(self, timeout: float = 30.0, stoppable: bool = True):
        until = self.now() + timeout
        while self.now() < until:
            m = re.search(r"([0-9A-Fa-f]{2})$", self.query("QG", stoppable))
            if m and not int(m.group(1), 16) & 0b1111:           # nothing moving, nothing waiting
                return
            self.sleep(0.02)
        raise MachineError("Die Platine wird nicht fertig")

    def settle(self):
        self._idle()

    def finish(self):
        self._idle()
        self.command("EM,0,0")

    def halt(self):
        self.write(b"ES\r", force=True)

    def after_halt(self):
        self.drain(0.3)
        self.write(b"ES\r", force=True)                          # in case a piece was still waiting
        self.drain(0.15)
        self.pen(False, stoppable=False)
        m = re.search(r"(-?\d+),(-?\d+)", self.query("QS", stoppable=False))
        self.drain(0.05)
        if m:                                                    # the board has counted every step
            a, b = int(m.group(1)), int(m.group(2))
            self.steps = (a, b)
            self.pos = ((a + b) / 2 / EBB_STEPS_PER_MM, (a - b) / 2 / EBB_STEPS_PER_MM)
        return "Der Stift ist oben. Die Motoren halten die Position, bis das Gerät ausgeschaltet wird."

    def go_home(self, layer):
        self.follow([self.pos, self.job.zero], layer, False)
        self.finish()
        return True


# ---------------------------------------------------------------------------- GRBL
class GrblDriver(Driver):
    """GRBL 1.1: one line, one "ok". GRBL plans the acceleration itself.

    Only about half a second of motion is sent ahead, in short pieces, so that a pause takes effect soon.
    """

    AHEAD, PIECE = 0.6, 0.25

    def __init__(self, link, job):
        super().__init__(link, job)
        self.s_max = 1000.0
        self.busy_until = 0.0
        self.start_at = None                   # machine coordinates of the zero point, for go_home()
        self.laser = self.m.tool == "laser"

    def command(self, text: str, timeout: float = 60.0, stoppable: bool = True) -> list[str]:
        """Send a line, wait for its ok. Returns the lines in between."""
        self.write(text.encode("ascii") + b"\n", force=not stoppable)
        seen = []
        while True:
            line = self.readline(timeout, stoppable)
            low = line.lower()
            if low == "ok":
                return seen
            if low.startswith("error"):
                raise MachineError(f"Das Gerät lehnt „{text}“ ab: {line}")
            if low.startswith("alarm"):
                raise MachineError(f"Das Gerät meldet {line} (Endschalter oder Referenzfahrt?). Bitte prüfen und neu starten")
            if low.startswith("grbl "):
                raise MachineError("Das Gerät hat sich während der Arbeit neu gestartet. Bitte Stromversorgung prüfen")
            seen.append(line)

    def connect(self):
        self.write(b"\n\n")
        self.drain(2.0 if isinstance(self.link, SerialLink) else 0.02)     # many boards restart when the port opens
        self.identify()
        state = self.state()
        if state.startswith("Alarm"):
            raise MachineError("Das Gerät ist im Alarmzustand. Bitte zuerst eine Referenzfahrt machen oder den Alarm "
                               "mit der Software des Herstellers aufheben")
        if not state.startswith("Idle"):
            raise MachineError(f"Das Gerät ist nicht bereit (Zustand: {state})")
        if self.laser:
            values = dict(re.findall(r"\$(\d+)=([\d.]+)", " ".join(self.command("$$"))))
            if values.get("32") not in ("1", "1.0"):
                raise MachineError("Der Laser-Modus ist aus ($32=0). Ohne ihn bleibt der Strahl im Stillstand an. "
                                   "Bitte am Gerät $32=1 einstellen")
            try:
                self.s_max = float(values["30"])
            except (KeyError, ValueError):
                raise MachineError("Das Gerät nennt keine höchste Laserleistung ($30)") from None
            if self.s_max <= 0:
                raise MachineError("Die höchste Laserleistung ($30) ist 0")

    def identify(self):
        self.version = " ".join(self.command("$I", 5.0))
        if "VER:1.1" not in self.version:
            raise MachineError(f"Am Anschluss meldet sich kein GRBL 1.1 (Antwort: {self.version[:60]!r})")

    def state(self, timeout: float = 2.0, stoppable: bool = True) -> str:
        """Status report: Idle, Run, Hold:0, Alarm …"""
        self.write(b"?", force=not stoppable)
        until = self.now() + timeout
        while True:
            line = self.readline(max(0.01, until - self.now()), stoppable)
            if line.startswith("<"):
                self.report = line
                return line[1:].split("|")[0].rstrip(">")

    def prepare(self):
        self.state()
        m = re.search(r"MPos:(-?[\d.]+),(-?[\d.]+)", self.report)
        self.start_at = (float(m.group(1)), float(m.group(2))) if m else None
        for line in gcode.header(self.job):
            self.command(line)
        if not self.laser:
            self.pen(False)
        self.pos = self.job.zero

    def pen(self, down: bool):
        if self.laser:
            return
        for line in gcode.pen_lines(self.job, down, self.layer):
            self.command(line)
        self._reserve(self.m.pen_time)

    def begin_layer(self, layer):
        self.layer = layer
        if self.laser:
            self.command("M5")
            self.command(gcode.laser_on(self.job, layer, self.s_max))

    def end_layer(self):
        if self.laser:
            self.command("M5")

    # ------------------------------------------------------------- motion
    def _reserve(self, seconds: float):
        self.busy_until = max(self.busy_until, self.now()) + seconds

    def _pace(self):
        """Wait until less than AHEAD seconds of motion are queued."""
        while (wait := self.busy_until - self.now() - self.AHEAD) > 0:
            self.check_stop()
            self.sleep(min(max(wait, 0.001), 0.05))

    def follow(self, points, layer, draws):
        speed = self.job.speed(layer) if draws else self.m.travel_speed
        plan = Plan(points, speed, self.m.accel)
        share = plan.seconds / plan.length if plan.length else 0
        piece = max(1.0, speed * self.PIECE)
        pts = plan.points
        for i in range(1, len(pts)):
            (ax, ay), (bx, by) = pts[i - 1], pts[i]
            d = plan.lengths[i - 1]
            n = max(1, math.ceil(d / piece)) if draws or not self.laser else 1
            for k in range(1, n + 1):
                self.check_stop()
                if self.pause_flag.is_set():
                    self._pause(draws)
                p = (ax + (bx - ax) * k / n, ay + (by - ay) * k / n)
                self._pace()
                self.command(gcode.draw(self.job, layer, p) if draws else gcode.travel(self.job, p, self.laser))
                self._reserve(d / n * share)
                self.progress(d / n, *p)

    def _pause(self, draws: bool):
        if self.laser:                         # hold: the head brakes, and with M4 the beam goes off at standstill
            self.write(b"!")
            self.on_pause()
            self.write(b"~")
            self.busy_until = self.now()
            return
        if draws:
            self.pen(False)                    # follows after the few pieces already sent
        self.settle()
        self.on_pause()
        if draws:
            self.pen(True)

    def settle(self):
        self.command("G4 P0.01", 120)          # answered when everything before it is done

    def finish(self):
        if self.laser:
            self.command("M5")
        self.settle()
        for line in gcode.footer():
            self.command(line)

    def halt(self):
        # laser: reset at once, the beam must go off. Pen: brake first, then the position stays valid
        self.write(b"\x18" if self.laser else b"!", force=True)

    def after_halt(self):
        if self.laser:
            self.drain(0.1)
            self.write(b"\x18", force=True)    # once more, to be sure
            self.drain(0.3)
            return ("Der Laser ist aus. Beim Sofortstopp kann die Position verloren gehen: Kopf vor dem nächsten "
                    "Start neu ausrichten oder eine Referenzfahrt machen.")
        until = self.now() + 2.0
        try:
            while not self.state(0.5, stoppable=False).startswith(("Hold:0", "Idle")) and self.now() < until:
                self.sleep(0.02)
        except MachineError:
            pass                               # no answer: reset anyway
        self.write(b"\x18", force=True)        # forget the moves still waiting
        self.drain(0.3)
        for line in ("G21", "G90", *gcode.pen_lines(self.job, False)):
            self.command(line, 5.0, stoppable=False)
        return "Der Stift ist oben. Vor dem nächsten Start den Kopf wieder zum Nullpunkt bringen."

    def go_home(self, layer):
        if self.laser or self.start_at is None:
            return False
        x, y = self.start_at                   # the reset has forgotten G92, the machine coordinates are still valid
        self.command(f"G53 G1 X{gcode.num(x)} Y{gcode.num(y)} {gcode.feed(self.m.travel_speed)}")
        self.command("G4 P0.01", 120)
        self.pos = self.job.zero
        return True


class DrawCoreDriver(GrblDriver):
    """iDraw: GRBL dialect on a CH340 port, the pen is moved by Z (0 = up, 5 = down)."""

    def identify(self):
        self.write(b"$B\n")
        self.drain(0.4 if isinstance(self.link, SerialLink) else 0.02)
        for _ in range(2):                     # the first answer may be empty
            self.write(b"v\n")
            try:
                self.version = self.readline(2.5)
            except MachineError:
                continue
            if self.version.lower().startswith("drawcore"):
                self.drain(0.05)
                return
        raise MachineError(f"Am Anschluss meldet sich kein iDraw mit DrawCore (Antwort: {self.version[:60]!r})")


DRIVERS = {"ebb": EBBDriver, "grbl": GrblDriver, "drawcore": DrawCoreDriver}


def open_driver(job: Job, port: str) -> Driver:
    """Driver for a real port, or for a simulated board with port "simulation"."""
    if port == "simulation":
        from .virtual import virtual_link
        return DRIVERS[job.machine.protocol](virtual_link(job.machine), job)
    return DRIVERS[job.machine.protocol](SerialLink(port or find_port(job.machine.protocol), job.machine.baud), job)
