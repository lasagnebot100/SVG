"""Simulated boards: they understand the serial commands and record what the machine would do.

The clock is simulated too. Waiting costs no real time, so a plot of three hours is checked in seconds.
trace is a list of (x1, y1, x2, y2, active) in machine mm from the zero point; active = pen down or beam on.
"""
from __future__ import annotations

import math
import re

from .profiles import EBB_MAX_STEP_RATE, EBB_STEPS_PER_MM, Machine


class VirtualLink:
    """Lines in, answers out, everything on a simulated clock."""

    def __init__(self, machine: Machine):
        self.m = machine
        self.time = 0.0
        self.inbox = b""
        self.outbox = b""
        self.log: list[str] = []
        self.trace: list[tuple] = []
        self.queue: list[dict] = []            # moves accepted, the first one is being executed
        self.closed = False
        self.broken = False                    # tests: cable pulled

    # clock --------------------------------------------------------
    def now(self) -> float:
        return self.time

    def sleep(self, seconds: float):
        self._advance(seconds)
        self._work()

    # serial port --------------------------------------------------
    def write(self, data: bytes):
        if self.closed or self.broken:
            raise OSError("Verbindung getrennt")
        self.inbox += self._realtime(data)
        self._work()

    def read(self) -> bytes:
        if self.closed or self.broken:
            raise OSError("Verbindung getrennt")
        self._work()
        if not self.outbox:                    # nothing to say: let time pass, at most to the end of a move
            rest = self.queue[0]["left"] if self.queue else 0.02
            self._advance(max(1e-6, min(0.02, rest)))
            self._work()
        out, self.outbox = self.outbox, b""
        return out

    def close(self):
        self.closed = True

    def say(self, text: str):
        self.outbox += text.encode("ascii") + b"\r\n"

    # queue of moves -----------------------------------------------
    def _advance(self, seconds: float):
        self.time += seconds
        while self.queue and seconds > 0 and not self._held():
            q = self.queue[0]
            step = min(seconds, q["left"])
            self._execute(q, q["left"] - step)
            q["left"] -= step
            seconds -= step
            if q["left"] <= 1e-12:
                self.queue.pop(0)

    def _execute(self, q: dict, left: float):
        """Record the part of a move between q["left"] and left."""
        if "to" not in q or q["seconds"] <= 0:
            return
        k = 1 - left / q["seconds"]
        (ax, ay), (bx, by) = q["from"], q["to"]
        p = (ax + (bx - ax) * k, ay + (by - ay) * k)
        self.trace.append((*self.head, *p, q["active"]))
        self.head = p

    head = (0.0, 0.0)

    def _held(self) -> bool:
        return False

    def _realtime(self, data: bytes) -> bytes:
        return data

    def _work(self):
        raise NotImplementedError

    # what tests want to know --------------------------------------
    def drawn(self) -> float:
        """Length drawn (pen down, beam on) in mm."""
        return sum(math.dist(t[:2], t[2:4]) for t in self.trace if t[4])


class VirtualEBB(VirtualLink):
    """EiBotBoard, legacy answers. One move runs, one waits; the next command is only read afterwards."""

    def __init__(self, machine: Machine, version: str = "EBBv13_and_above EB Firmware Version 2.8.1"):
        super().__init__(machine)
        self.version = version
        self.pen_up = True
        self.motors = False
        self.down_height = self.up_height = None

    def steps(self) -> tuple[int, int]:
        x, y = self.head
        return round((x + y) * EBB_STEPS_PER_MM), round((x - y) * EBB_STEPS_PER_MM)

    def _work(self):
        while b"\r" in self.inbox:
            line = self.inbox.split(b"\r", 1)[0].decode("ascii")
            if line.split(",")[0] in ("SM", "SP", "EM") and len(self.queue) >= 2:
                return                                          # blocked until there is room
            self.inbox = self.inbox.split(b"\r", 1)[1]
            if line:
                self.log.append(line)
                self._command(line)

    def _target(self):
        return next((q["to"] for q in reversed(self.queue) if "to" in q), self.head)

    def _command(self, line: str):
        name, *args = line.split(",")
        if name == "V":
            return self.say(self.version)
        if name == "QG":
            busy = any("to" in q for q in self.queue[:1])
            bits = (16 if self.pen_up else 0) | (8 if self.queue else 0) | (6 if busy else 0) | (len(self.queue) > 1)
            return self.say(f"{bits:02X}")
        if name == "QC":
            self.say("0394,0300")
        elif name == "QS":
            self.say("{},{}".format(*self.steps()))
        elif name == "ES":
            self.say("1" if self.queue else "0")
            self.queue.clear()
        elif name == "SC":
            if args[0] == "4":
                self.up_height = int(args[1])
            if args[0] == "5":
                self.down_height = int(args[1])
        elif name == "EM":
            self.motors = args[0] != "0"
        elif name == "SP":
            self.pen_up = args[0] == "1"                        # commanded state; the moves carry their own
            self.queue.append({"seconds": int(args[1]) / 1000, "left": int(args[1]) / 1000})
        elif name == "SM":
            ms, a, b = map(int, args)
            if ms < 1:
                return self.say("!6 Err: Invalid parameter value")
            for axis, n in ((1, a), (2, b)):
                if abs(n) / ms * 1000 > EBB_MAX_STEP_RATE:
                    return self.say(f"!0 Err: <axis{axis}> step rate too high")
            x, y = self._target()
            to = (x + (a + b) / 2 / EBB_STEPS_PER_MM, y + (a - b) / 2 / EBB_STEPS_PER_MM)
            self.queue.append({"from": (x, y), "to": to, "seconds": ms / 1000, "left": ms / 1000,
                               "active": not self.pen_up})
        else:
            return self.say(f"!8 Err: Unknown command '{name}'")
        self.say("OK")


class VirtualGrbl(VirtualLink):
    """GRBL 1.1 with 15 planned moves. Acceleration is left out, speeds are the programmed ones."""

    BLOCKS = 15

    def __init__(self, machine: Machine, laser_mode: bool = True, answer: str = "[VER:1.1h.20190825:]"):
        super().__init__(machine)
        self.settings = {"30": "1000", "31": "0", "32": "1" if laser_mode else "0"}
        self.answer = answer
        self.hold = self.alarm = False
        self.offset = (0.0, 0.0)               # G92
        self.motion, self.feed, self.spindle, self.power, self.z = "G0", 0.0, "M5", 0.0, machine.pen_up
        self.waiting: str | None = None        # a line that waits for the moves before it

    def _held(self):
        return self.hold

    def _realtime(self, data: bytes) -> bytes:
        rest = b""
        for c in data:
            if c == 0x18:
                moving = bool(self.queue) and not self.hold
                self.queue.clear()
                self.inbox, rest, self.waiting, self.hold = b"", b"", None, False
                self.motion, self.spindle, self.power, self.offset = "G0", "M5", 0.0, (0.0, 0.0)
                self.log.append("<reset>")
                if moving:
                    self.alarm = True
                    self.say("ALARM:3")
                self.say("Grbl 1.1h ['$' for help]")
            elif c == ord("!"):
                self.hold = bool(self.queue)
                self.log.append("<hold>")
            elif c == ord("~"):
                self.hold = False
                self.log.append("<resume>")
            elif c == ord("?"):
                state = "Alarm" if self.alarm else "Hold:0" if self.hold else "Run" if self.queue else "Idle"
                self.say(f"<{state}|MPos:{self.head[0]:.3f},{self.head[1]:.3f},0.000|FS:0,0>")
            else:
                rest += bytes([c])
        return rest

    def beam(self) -> bool:
        """Is the laser on right now? With M4 only while a G1 is being executed."""
        return self.spindle != "M5" and self.power > 0 and bool(self.queue) and not self.hold and bool(
            self.queue[0].get("active"))

    def _work(self):
        while True:
            if self.waiting is None:
                if b"\n" not in self.inbox:
                    return
                line, self.inbox = self.inbox.split(b"\n", 1)
                self.waiting = line.decode("ascii").strip()
                if self.waiting:
                    self.log.append(self.waiting)
            line = self.waiting
            if re.match(r"(G4|M\d|G92)", line) and self.queue:
                return                                          # waits for all moves
            if len(self.queue) >= self.BLOCKS:
                return
            self.waiting = None
            self.say(self._line(line) or "ok")

    def _line(self, line: str):
        if not line or line.startswith("$"):
            if line == "$$":
                for k, v in self.settings.items():
                    self.say(f"${k}={v}")
            elif line == "$I":
                self.say(self.answer)
            return None
        if self.alarm:
            return "error:9"
        words = re.findall(r"([A-Z])(-?\d*\.?\d+)", line)
        values = {k: float(v) for k, v in words if k not in "GM"}
        codes = [k + v for k, v in words if k in "GM"]
        if "F" in values:
            self.feed = values["F"]
        if "S" in values:
            self.power = values["S"]
        for c in codes:
            if c in ("G0", "G1"):
                self.motion = c
            elif c in ("M3", "M4", "M5"):
                self.spindle = c
            elif c not in ("G4", "G17", "G21", "G53", "G90", "G92", "G92.1", "G94", "M0", "M2"):
                return "error:20"
        if "G92" in codes:
            self.offset = (self.head[0] - values.get("X", 0), self.head[1] - values.get("Y", 0))
            return None
        if "G92.1" in codes:
            self.offset = (0.0, 0.0)
            return None
        if "G4" in codes:
            if values["P"] > 0:
                self.queue.append({"seconds": values["P"], "left": values["P"]})
                self.waiting = "G4 P0"                          # answered when the time is over
                return self._later()
            return None
        if "Z" in values:
            self.z = values["Z"]
        if "X" in values or "Y" in values:
            if self.motion == "G1" and self.feed <= 0:
                return "error:22"
            ox, oy = (0.0, 0.0) if "G53" in codes else self.offset
            start = next((q["to"] for q in reversed(self.queue) if "to" in q), self.head)
            to = (values["X"] + ox if "X" in values else start[0], values["Y"] + oy if "Y" in values else start[1])
            seconds = math.dist(start, to) / (self.feed / 60 if self.motion == "G1" else 200.0)
            if seconds > 0:
                self.queue.append({"from": start, "to": to, "seconds": seconds, "left": seconds,
                                   "active": self._active()})
        return None

    def _later(self):
        return "[MSG:]"

    def _active(self) -> bool:
        if self.m.tool == "laser":
            return self.spindle != "M5" and self.power > 0 and self.motion == "G1"
        if self.m.pen_mode == "z":
            return self.z == self.m.pen_down
        return self.spindle == "M3" and self.power == self.m.pen_down


class VirtualDrawCore(VirtualGrbl):
    def _line(self, line: str):
        if line == "v":
            return "DrawCore V2.17.20230520"
        return super()._line(line)


def virtual_link(machine: Machine) -> VirtualLink:
    return {"ebb": VirtualEBB, "grbl": VirtualGrbl, "drawcore": VirtualDrawCore}[machine.protocol](machine)
