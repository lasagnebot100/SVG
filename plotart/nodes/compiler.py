"""Übersetzt einen Baustein-Graphen in den Quelltext einer plotart-Skizze.

Jeder Wert landet so weit außen wie möglich: Festes steht ganz oben und wird einmal berechnet,
Zeitabhängiges in draw(), und was sich je Punkt oder Linie ändert, in deren Schleife. Dafür kennt
jeder Baustein seine Abhängigkeiten: "time", "copy" (Nummer der Kopie) und "item" (Punkt/Linie).
"""
from __future__ import annotations

import ast
import builtins
import hashlib
import json
import keyword
import math
import re

FORMAT = 1
MAX_NODES = 400
MAX_LINES = 5000
MARK = "# plotart-bausteine"
_TRAILER = re.compile(r"^# plotart-bausteine (\d+) ([0-9a-f]{12})[^\n]*\n((?:#: [^\n]*(?:\n|\Z))+)", re.M)
_COMPOUND = re.compile(r"[-+*/% ]")
_CALL = re.compile(r"[\w.]+\([^()]*\)\Z")
_COLOR = re.compile(r"#[0-9a-fA-F]{6}\Z")
_ITEM = frozenset({"item"})
# erlaubte Umwandlungen beim Verbinden (von, nach)
CASTS = {("linien", "punkte"), ("punkte", "linien"), ("zahl", "farbe")}


class GraphError(Exception):
    def __init__(self, message: str, node: str | None = None):
        super().__init__(message)
        self.node = node


class Env:
    """Ein Code-Block (oben, draw(), Kopien-Schleife oder Punkt-Schleife)."""

    def __init__(self, parent=None, provides=(), items: str | None = None):
        self.parent, self.provides, self.items = parent, frozenset(provides), items
        self.lines: list[tuple[int, str, str | None]] = []
        self.memo: dict[str, dict] = {}
        self.used: set[str] = set()
        self.suffix = ""                      # Schleife in einer Schleife: x_2, y_2, i_2

    def has_item(self) -> bool:
        return "item" in self.provides or self.parent is not None and self.parent.has_item()


def _reserved() -> set[str]:
    from ..sketch.core import Sketch
    from ..sketch.runner import build_namespace
    return {*build_namespace(Sketch(1)), *keyword.kwlist, *keyword.softkwlist, *dir(builtins),
            "setup", "draw", "np", "i", "x", "y", "z", "p", "k", "r", "linie", "kopie", "drehung", "neigung", "a", "b",
            *(f"{v}_{n}" for v in ("i", "x", "y", "z", "drehung", "neigung") for n in range(2, 30))}


def num(v: float) -> str:
    v = round(float(v), 6)
    return str(int(v)) if v == int(v) else repr(v)


def atom(expr: str) -> str:
    """Klammert zusammengesetzte Ausdrücke, damit sie sich in jede Formel einsetzen lassen."""
    if _COMPOUND.search(expr) and not _CALL.match(expr):
        return f"({expr})"
    return expr


class Compiler:
    def __init__(self, graph: dict):
        from .catalog import NODES
        if not isinstance(graph, dict) or not isinstance(graph.get("nodes"), list):
            raise GraphError("Das ist kein Baustein-Graph.")
        if int(graph.get("version") or 1) > FORMAT:
            raise GraphError("Diese Bausteine stammen aus einer neueren plotart-Version. Bitte plotart aktualisieren.")
        if len(graph["nodes"]) > MAX_NODES:
            raise GraphError(f"Zu viele Bausteine (höchstens {MAX_NODES}).")
        self.nodes, self.values, self.links = {}, {}, {}
        for n in graph["nodes"]:
            nid, kind = str(n.get("id")), n.get("type")
            if kind not in NODES:
                raise GraphError(f"Unbekannter Baustein „{kind}“. Vielleicht ist diese plotart-Version zu alt.", nid)
            if nid in self.nodes:
                raise GraphError(f"Die Kennung {nid} kommt doppelt vor.", nid)
            self.nodes[nid] = NODES[kind]
            self.values[nid] = dict(n.get("values") or {})
        for link in graph.get("links") or []:
            (a, out), (b, port) = link["from"], link["to"]
            if a not in self.nodes or b not in self.nodes:
                raise GraphError("Eine Verbindung führt ins Leere.")
            o = self.nodes[a].output(out)
            p = self.nodes[b].port(port)
            if o is None or p is None:
                raise GraphError("Eine Verbindung passt zu keinem Anschluss.", b)
            if o.type != p.type and (o.type, p.type) not in CASTS:
                raise GraphError(f"„{o.label}“ passt nicht an „{p.label}“.", b)
            if (b, port) in self.links:
                raise GraphError(f"An „{p.label}“ hängen zwei Verbindungen.", b)
            self.links[(b, port)] = (a, out)
        self.title = str(graph.get("title") or "Bausteine: Ohne Titel")
        self.warnings: list[str] = []
        self.names = _reserved()
        self.root = Env()
        self.count = 0
        self.shared: dict = {}
        self.env = self.root
        self._deps: dict[str, frozenset] = {}
        self._visiting: list[str] = []

    # ------------------------------------------------------------ Abhängigkeiten
    def port_deps(self, nid: str, port) -> frozenset:
        link = self.links.get((nid, port.key))
        if link:
            d = self.deps(link[0]) | (_ITEM if self.nodes[link[0]].output(link[1]).field else frozenset())
            if port.fixed and d:
                raise GraphError(f"„{port.label}“ gilt nur beim Start und kann sich nicht laufend ändern. "
                                 "Verbinde hier eine feste Zahl oder einen Regler.", nid)
            return d
        if self.values[nid].get(port.key) is None and port.auto in ("x", "y", "i"):
            return frozenset({"item"})
        return frozenset()

    def deps(self, nid: str) -> frozenset:
        if nid in self._deps:
            return self._deps[nid]
        if nid in self._visiting:
            raise GraphError("Diese Verbindung läuft im Kreis: Ein Baustein hängt von sich selbst ab.", nid)
        self._visiting.append(nid)
        spec = self.nodes[nid]
        own = spec.own(self, nid) if callable(spec.own) else spec.own
        found = set(own)
        for port in self.ports(nid):
            d = self.port_deps(nid, port)
            found |= d - {"item"} if port.field else d
        self._visiting.pop()
        # Nur Zahlen und Farben dürfen sich je Punkt ändern
        if "item" in found and any(o.type not in ("zahl", "farbe", "koerper") for o in spec.outputs):
            if spec.key == "szene":
                raise GraphError("Ein Wert des Körpers ändert sich je Punkt. Verbinde den Körper zuerst mit "
                                 "„Körper an Punkten“, „Körper rundum“ oder „Würfelgitter“.", nid)
            bad = next((p.label for p in self.ports(nid) if not p.field and "item" in self.port_deps(nid, p)), "")
            raise GraphError(f"„{spec.title}“: Der Wert an „{bad}“ ändert sich je Punkt, hier ist aber eine einzige "
                             "Zahl nötig.", nid)
        if "copy" in found and spec.provides_copy:
            found -= {"copy"}
        self._deps[nid] = frozenset(found)
        return self._deps[nid]

    def ports(self, nid: str) -> list:
        """Eingänge; mehrfache (ebene1, ebene2 …) in der Reihenfolge ihrer Nummer."""
        spec, out = self.nodes[nid], []
        for p in spec.inputs:
            if p.multi:
                keys = [k for (n, k) in self.links if n == nid and re.fullmatch(re.escape(p.key) + r"\d+", k)]
                out += [spec.port(k) for k in sorted(keys, key=lambda k: int(k[len(p.key):]))]
            else:
                out.append(p)
        return out

    # ------------------------------------------------------------ Blöcke
    def place(self, deps, nid: str) -> Env:
        """Äußerster Block, in dem alles Nötige bekannt ist."""
        need, env, target = set(deps), self.env, None
        while env is not None:
            hit = need & env.provides
            if hit:
                target = target or env
                need -= hit
            env = env.parent
        if need:
            what = {"item": "einen Punkt oder eine Linie", "copy": "eine Kopie", "time": "eine Zeit"}[sorted(need)[0]]
            raise GraphError(f"„{self.nodes[nid].title}“ braucht {what}, davon gibt es hier keine(n).", nid)
        return target or self.root

    def item_env(self, nid: str) -> Env:
        env = self.env
        while env is not None and "item" not in env.provides:
            env = env.parent
        if env is None:
            raise GraphError("Hier gibt es keinen einzelnen Punkt, auf den sich der Wert beziehen könnte.", nid)
        return env

    def name(self, base: str) -> str:
        cand, k = base, 2
        while cand in self.names:
            cand, k = f"{base}_{k}", k + 1
        self.names.add(cand)
        return cand

    def value(self, nid: str, out: str) -> str:
        """Ausdruck für einen Ausgang; berechnet wird jeder Baustein je Block nur einmal."""
        env, spec = self.place(self.deps(nid), nid), self.nodes[nid]
        saved, self.env = self.env, env
        try:
            if nid not in env.memo:
                res = spec.emit(NodeContext(self, nid))
                env.memo[nid] = ({spec.outputs[0].key: res} if isinstance(res, str) else dict(res), {})
            raw, done = env.memo[nid]
            port = spec.output(out)
            if out not in done:                       # Variable erst, wenn der Ausgang gebraucht wird
                expr = raw[out]
                if not spec.atom and not re.fullmatch(r"\w+", expr):
                    var = self.name(port.var or spec.var or spec.key)
                    self.add(f"{var} = {expr}", nid)
                    expr = var
                done[out] = expr
            result = done[out]
        finally:
            self.env = saved
        if not port.field:
            return result
        env = self.place(self.deps(nid) | _ITEM, nid)     # Liste mit einem Wert je Punkt: den passenden herausholen
        if (nid, out) not in env.memo:
            saved, self.env = self.env, env
            try:
                var = self.name(port.one)
                self.add(f"{var} = {result}[{NodeContext(self, nid).item('i')} % len({result})]", nid)
                env.memo[nid, out] = var
            finally:
                self.env = saved
        return env.memo[nid, out]

    def layer(self, nid: str):
        self.deps(nid)                       # Kreise und unpassende Werte vorab melden
        self.nodes[nid].emit(NodeContext(self, nid))

    def add(self, text: str, nid: str | None, indent: int = 0):
        self.env.lines.append((indent, text, nid))
        self.count += 1
        if self.count > MAX_LINES:
            raise GraphError("Die Skizze wird zu lang. Verwende dieselbe Ebene nicht so oft mehrfach.", nid)

    # ------------------------------------------------------------ Skizze
    def run(self) -> dict:
        outs = [n for n, spec in self.nodes.items() if spec.key == "bild"]
        if len(outs) != 1:
            raise GraphError("Es braucht genau einen Baustein „Bild“ als Ziel."
                             if not outs else "Es darf nur einen Baustein „Bild“ geben.", outs[1] if outs else None)
        bild = outs[0]
        animated = "time" in self.deps(bild)
        c = NodeContext(self, bild)
        w, h = (int(c.number(k, 16, 10000)) for k in ("breite", "hoehe"))
        head = [(0, f"size({w}, {h})", bild)]
        if animated:
            head.append((0, f"animation(frames={int(c.number('bilder', 2, 100000))}, "
                            f"fps={int(c.number('fps', 1, 120))})", bild))
        body = Env(self.root, {"time"})
        self.env = body
        self.add(f"background({c.color('hintergrund')})", bild)
        ports = [p for p in self.ports(bild) if p.type == "ebene"]
        if not ports:
            self.warnings.append("Am Bild hängt noch keine Ebene. Verbinde einen Baustein aus „Zeichnen“ damit.")
        for p in ports:
            self.layer(self.links[(bild, p.key)][0])
        title = re.sub(r"\s+", " ", self.title).replace("\\", "/").replace('"', "'").strip()
        lines = [(0, f'"""{title}"""', None), *head, *self.root.lines]
        if animated:
            lines += [(0, "", None), (0, "", None), (0, "def draw():", None)]
            lines += [(d + 1, s, n) for d, s, n in body.lines]
        else:
            lines += [(0, "", None), *body.lines]
        text = "\n".join("    " * d + s if s else "" for d, s, _ in lines) + "\n"
        text = re.sub(r"(?<=[(,])( ?)\((\w+ / \d+)\)(?=[,)])", r"\1\2", text)     # f((width / 2)) → f(width / 2)
        text = re.sub(r"(?<=[ (,])--(?=\d)", "", text)                            # --90 → 90
        return {"code": text, "lines": {str(k + 1): n for k, (_, _, n) in enumerate(lines) if n},
                "animated": animated, "warnings": self.warnings}


class NodeContext:
    """Was ein Baustein beim Übersetzen sieht: seine Eingänge, Einstellungen und Helfer."""

    def __init__(self, comp: Compiler, nid: str):
        self.comp, self.nid = comp, nid
        self.spec, self.vals = comp.nodes[nid], comp.values[nid]

    # ---- Einstellungen
    def number(self, key: str, lo=None, hi=None) -> float:
        port = self.spec.port(key) or self.spec.setting(key)
        v = self.vals.get(key)
        v = port.default if v is None or v == "" else v
        try:
            v = float(v)
        except (TypeError, ValueError):
            v = math.nan
        if not math.isfinite(v):
            raise GraphError(f"„{port.label}“ braucht eine Zahl.", self.nid)
        if lo is not None and not lo <= v <= hi:
            raise GraphError(f"„{port.label}“ muss zwischen {num(lo)} und {num(hi)} liegen.", self.nid)
        return v

    def option(self, key: str):
        s = self.spec.setting(key)
        v = self.vals.get(key, s.default)
        if s.kind == "bool":
            return bool(v)
        if s.kind == "choice" and v not in [c[0] for c in s.choices]:
            raise GraphError(f"„{s.label}“: Die Auswahl „{v}“ gibt es nicht.", self.nid)
        return str(v)

    # ---- Eingänge
    def linked(self, key: str) -> bool:
        return (self.nid, key) in self.comp.links

    def varies(self, key: str) -> bool:
        """Ändert sich der Wert je Punkt bzw. Linie?"""
        return "item" in self.comp.port_deps(self.nid, self.spec.port(key))

    def n(self, key: str) -> str:
        """Zahl als Ausdruck, der sich gefahrlos in eine Formel einsetzen lässt."""
        port, link = self.spec.port(key), self.comp.links.get((self.nid, key))
        if link:
            v = atom(self.comp.value(*link))
            return f"int({v})" if port.int else v
        if self.vals.get(key) in (None, "") and port.auto:
            if port.auto in ("x", "y", "i"):
                return self.item(port.auto)
            return atom(port.auto)
        v = self.number(key)
        return num(int(v) if port.int else v)

    def color(self, key: str) -> str:
        port, link = self.spec.port(key), self.comp.links.get((self.nid, key))
        if link:
            v = self.comp.value(*link)
            if self.comp.nodes[link[0]].output(link[1]).type == "zahl":
                return f"color(255 * constrain({v}, 0, 1))"
            return v
        v = str(self.vals.get(key) or port.default)
        if not _COLOR.match(v):
            raise GraphError(f"„{port.label}“ braucht eine Farbe wie #1f5fbf.", self.nid)
        return f'"{v.lower()}"'

    def list(self, key: str) -> str:
        """Name der Liste (Punkte oder Linien) an diesem Eingang."""
        port, link = self.spec.port(key), self.comp.links.get((self.nid, key))
        if not link:
            raise GraphError(f"„{self.spec.title}“: An „{port.label}“ fehlt eine Verbindung.", self.nid)
        v = self.comp.value(*link)
        have = self.comp.nodes[link[0]].output(link[1]).type
        if have == port.type:
            return v
        return f"[p for linie in {v} for p in linie]" if port.type == "punkte" else f"[{v}]"

    # ---- Ausgabe
    def line(self, text: str, indent: int = 0):
        self.comp.add(text, self.nid, indent)

    def var(self, base: str, expr: str) -> str:
        """Eigene Variable im aktuellen Block."""
        name = self.comp.name(base)
        self.line(f"{name} = {expr}")
        return name

    def static(self, base: str, expr: str) -> str:
        saved, self.comp.env = self.comp.env, self.comp.root
        try:
            return self.var(base, expr)
        finally:
            self.comp.env = saved

    def once(self, key, base: str, expr: str) -> str:
        """Wie static(), aber für denselben Schlüssel nur einmal, auch wenn mehrere Bausteine es brauchen."""
        shared = self.comp.shared
        if key not in shared:
            shared[key] = self.static(base, expr)
        return shared[key]

    def static_lines(self, lines: list[str]):
        saved, self.comp.env = self.comp.env, self.comp.root
        try:
            for text in lines:
                self.line(text)
        finally:
            self.comp.env = saved

    def static_text(self, key, base: str, before: str, text: str, after: str) -> str:
        """Mehrzeiligen Text (Shader) ganz oben ablegen: name = before + \"\"\"text\"\"\" + after."""
        shared = self.comp.shared
        if key not in shared:
            name = shared[key] = self.comp.name(base)
            text = re.sub(r"\r\n?|[\v\f\x1c-\x1e\x85\u2028\u2029]", "\n", text).replace("\x00", "").strip("\n")
            text = text.replace("\\", "\\\\").replace('"', '\\"') if '"' in text or "\\" in text else text
            self.static_lines([f'{name} = {before}"""', *text.split("\n"), f'"""{after}'])
        return shared[key]

    def per_frame(self, key, base: str, expr: str) -> str:
        """Einmal je Bild berechnen und in allen Bausteinen verwenden."""
        env = self.comp.place({"time"}, self.nid)
        if ("frame", key) not in env.memo:
            saved, self.comp.env = self.comp.env, env
            try:
                env.memo["frame", key] = self.var(base, expr)
            finally:
                self.comp.env = saved
        return env.memo["frame", key]

    def hoist(self, base: str, make, keys) -> str:
        """Aufwendiges so weit außen wie möglich berechnen: Nur die Eingänge keys entscheiden, wie oft."""
        deps = frozenset().union(*(self.comp.port_deps(self.nid, self.spec.port(k)) for k in keys))
        env = self.comp.place(deps, self.nid)
        if (self.nid, base) not in env.memo:
            saved, self.comp.env = self.comp.env, env
            try:
                env.memo[self.nid, base] = self.var(base, make())
            finally:
                self.comp.env = saved
        return env.memo[self.nid, base]

    def item(self, what: str) -> str:
        """x, y oder i des aktuellen Punkts; "anteil" läuft über alle Punkte von 0 bis 1."""
        env = self.comp.item_env(self.nid)
        if what in ("i", "anteil") and env.items is None:
            raise GraphError("Hier gibt es keine Nummer, nur eine Position (x, y).", self.nid)
        env.used.add("i" if what == "anteil" else what)
        if what == "anteil":
            return f"i{env.suffix} / max(1, len({env.items}) - 1)"
        return what + env.suffix

    def _block(self, env: Env, body) -> list:
        saved, self.comp.env = self.comp.env, env
        try:
            body()
        finally:
            self.comp.env = saved
        return env.lines

    def _emit_block(self, header: list[str], lines: list, depth: int = 1):
        out = self.comp.env.lines
        for d, text in enumerate(header):
            out.append((d, text, self.nid))
        out.extend((ind + depth, s, n) for ind, s, n in lines)

    def named(self, expr: str, base: str) -> str:
        return expr if re.fullmatch(r"\w+", expr) else self.var(base, expr)

    def each_point(self, points: str, body):
        points = self.named(points, "punktliste")
        env = Env(self.comp.env, {"item"}, points)
        lines = self._block(env, body)
        self._emit_block([f"for i, (x, y) in enumerate({points}):" if "i" in env.used
                          else f"for x, y in {points}:"], lines)

    def each_line(self, lines_: str, body, center: str = "centroid(linie)"):
        lines_ = self.named(lines_, "linienliste")
        env = Env(self.comp.env, {"item"}, lines_)
        lines = self._block(env, body)
        if env.used & {"x", "y"}:
            lines.insert(0, (0, f"x, y = {center}", self.nid))
        self._emit_block([f"for i, linie in enumerate({lines_}):" if "i" in env.used
                          else f"for linie in {lines_}:"], lines)

    def each_line_point(self, lines_: str, body, target: str):
        """Jeden Punkt jeder Linie umrechnen; body gibt die neuen Koordinaten zurück."""
        lines_ = self.named(lines_, "linienliste")
        env, res = Env(self.comp.env, {"item"}, lines_), []
        lines = self._block(env, lambda: res.append(body()))
        self._emit_block([f"for i, linie in enumerate({lines_}):" if "i" in env.used
                          else f"for linie in {lines_}:"], [
            (0, "neu = []", self.nid), (0, "for x, y in linie:", self.nid),
            *[(d + 1, s, n) for d, s, n in lines],
            (1, f"neu.append({res[0]})", self.nid), (0, f"{target}.append(neu)", self.nid)])

    def function(self, base: str, body) -> str:
        """Funktion f(x, y) aus einem Wert, der von der Position abhängt."""
        name, res = self.comp.name(base), []
        env = Env(self.comp.env, {"item"}, None)
        lines = self._block(env, lambda: res.append(body()))
        self._emit_block([f"def {name}(x, y):"], [*lines, (0, f"return {res[0]}", self.nid)])
        return name

    def copies(self, count: str, before, key: str):
        """Ebene mehrfach zeichnen; before() liefert die Transformationen je Kopie."""
        env = Env(self.comp.env, {"copy"})
        env.items = count

        def body():
            before()
            self.comp.layer(self.comp.links[(self.nid, key)][0])
        lines = self._block(env, body)
        self._emit_block([f"for kopie in range({count}):", "with push():"], lines, 2)

    def with_push(self, before, key: str):
        env = Env(self.comp.env)

        def body():
            before()
            self.comp.layer(self.comp.links[(self.nid, key)][0])
        lines = self._block(env, body)
        self._emit_block(["with push():"], lines)

    def block(self, header: list[str], body):
        """Eigener Block unter den Kopfzeilen, z. B. with push():"""
        lines = self._block(Env(self.comp.env), body)
        self._emit_block(header, lines or [(0, "pass", self.nid)], len(header))

    def sub(self, key: str):
        """Ebene oder Körper am Eingang hier zeichnen."""
        self.comp.layer(self.comp.links[(self.nid, key)][0])

    def each_body(self, items: str, target: str, key: str, before):
        """Körper für jede Stelle zeichnen. target: Schleifenvariablen mit {s} als Zusatz, z. B. "(x{s}, y{s})"."""
        items = self.named(items, "stellen")
        env = Env(self.comp.env, _ITEM, items)
        if self.comp.env.has_item():
            depth, e = 1, self.comp.env
            while e is not None:
                depth, e = depth + ("item" in e.provides), e.parent
            env.suffix = f"_{depth}"

        def body():
            before(env.suffix)
            self.sub(key)
        lines = self._block(env, body)
        self._emit_block([f"for i{env.suffix}, {target.format(s=env.suffix)} in enumerate({items}):", "with push():"],
                         lines, 2)

    def need_layer(self, key: str = "ebene"):
        if not self.linked(key):
            raise GraphError(f"„{self.spec.title}“: Hier fehlt noch eine Ebene.", self.nid)


# ---------------------------------------------------------------------------- Formel-Baustein
_FUNCS = {"sin", "cos", "tan", "asin", "acos", "atan", "atan2", "sqrt", "exp", "log", "floor", "ceil", "abs", "min",
          "max", "round", "pow", "constrain", "smoothstep", "lerp", "radians", "degrees"}
_CONSTS = {"pi": "PI", "tau": "TAU", "PI": "PI", "TAU": "TAU"}
_ALLOWED = (ast.Expression, ast.BinOp, ast.UnaryOp, ast.Constant, ast.Name, ast.Call, ast.Load, ast.Add, ast.Sub,
            ast.Mult, ast.Div, ast.Mod, ast.Pow, ast.FloorDiv, ast.USub, ast.UAdd, ast.IfExp, ast.Compare, ast.Lt,
            ast.LtE, ast.Gt, ast.GtE, ast.Eq, ast.NotEq)


def formula_expr(text: str, ports: dict, nid: str) -> str:
    """Prüft eine Formel und setzt die Eingänge ein. ports: Name → Funktion, die den Ausdruck liefert."""
    try:
        tree = ast.parse(text.strip().replace("^", "**"), mode="eval")
    except (SyntaxError, ValueError, RecursionError, MemoryError):
        raise GraphError("Die Formel ist unvollständig oder falsch geschrieben, z. B. sin(a) * 40 + b.", nid) from None
    calls = {id(n.func) for n in ast.walk(tree) if isinstance(n, ast.Call)}
    for n in ast.walk(tree):
        if not isinstance(n, _ALLOWED) or isinstance(n, ast.Constant) and type(n.value) not in (int, float):
            raise GraphError("Die Formel darf nur Zahlen, a, b, c, d, Rechenzeichen und Funktionen wie sin() enthalten.",
                             nid)
        if isinstance(n, ast.Call) and (not isinstance(n.func, ast.Name) or n.keywords):
            raise GraphError("Diese Schreibweise kennt die Formel nicht.", nid)
        if isinstance(n, ast.Name) and n.id not in (_FUNCS if id(n) in calls else {*ports, *_CONSTS}):
            raise GraphError(f"„{n.id}“ kennt die Formel nicht. Erlaubt sind a, b, c, d, pi und Funktionen wie sin().", nid)

    class Insert(ast.NodeTransformer):
        def visit_Name(self, node):
            if id(node) in calls:
                return node
            if node.id in ports:
                return ast.parse(ports[node.id](), mode="eval").body
            return ast.Name(_CONSTS[node.id], ast.Load())
    return ast.unparse(Insert().visit(tree))


# ---------------------------------------------------------------------------- Graph ↔ Datei
def _digest(code: str) -> str:
    lines = [ln.rstrip() for ln in code.replace("\r\n", "\n").strip().split("\n")]
    return hashlib.sha256("\n".join(lines).encode()).hexdigest()[:12]


def _clean(graph: dict) -> dict:
    """Nur, was zum Graphen gehört, in fester Reihenfolge."""
    return {"version": FORMAT, "title": str(graph.get("title") or ""),
            "nodes": [{"id": str(n["id"]), "type": n["type"], "x": round(float(n.get("x") or 0)),
                       "y": round(float(n.get("y") or 0)), "values": n.get("values") or {}} for n in graph["nodes"]],
            "links": [{"from": list(k["from"]), "to": list(k["to"])} for k in graph.get("links") or []]}


def _trailer(code: str, graph: dict) -> str:
    # Leerzeichen maskiert, damit kein Editor Zeilenenden „aufräumt“ und den Graphen dabei beschädigt
    data = json.dumps(_clean(graph), ensure_ascii=False, separators=(",", ":")).replace(" ", "\\u0020")
    chunks = [data[k:k + 110] for k in range(0, len(data), 110)]
    return (f"{MARK} {FORMAT} {_digest(code)} (für die Baustein-Ansicht im Studio, bitte nicht ändern)\n"
            + "".join(f"#: {c}\n" for c in chunks))


def compile_graph(graph: dict) -> dict:
    """Graph → {"source", "lines": {Zeile: Baustein}, "animated", "warnings"} oder {"graph_error", "node"}."""
    try:
        out = Compiler(graph).run()
        out["source"] = out["code"] + "\n\n" + _trailer(out.pop("code"), graph)
        return out
    except GraphError as exc:
        return {"graph_error": str(exc), "node": exc.node}
    except (KeyError, TypeError, ValueError, IndexError, AttributeError) as exc:
        return {"graph_error": f"Der Baustein-Graph ist beschädigt ({type(exc).__name__}: {exc}).", "node": None}
    except RecursionError:
        return {"graph_error": "Zu viele Bausteine hängen hintereinander.", "node": None}


def open_source(source: str) -> dict:
    """Graph aus einer Skizze lesen → {"graph" oder None, "modified": Code von Hand geändert?}."""
    source = source.replace("\r\n", "\n")
    found = list(_TRAILER.finditer(source))
    if not found:
        return {"graph": None, "modified": False}
    m = found[-1]
    try:
        graph = json.loads("".join(ln[3:].rstrip() for ln in m.group(3).rstrip("\n").split("\n")))
        graph = _clean(graph)
    except (ValueError, KeyError, TypeError):
        return {"graph": None, "modified": False, "graph_error": "Die gespeicherten Bausteine sind beschädigt."}
    rest = source[:m.start()] + source[m.end():]
    return {"graph": graph, "modified": _digest(rest) != m.group(2)}
