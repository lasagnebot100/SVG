"""A stand-in for TouchDesigner's "td" module, as far as td_build.py and td_core.py use it.

Written after https://docs.derivative.ca (OP, COMP, Page, Par, Script and WebSocket classes). Strict on purpose:
unknown parameters and operator types raise errors, custom parameter names must follow the rules.
"""
import re
import types

NODE_PARS = {
    "textDAT": (), "websocketDAT": ("active", "netaddress", "port", "timeout", "callbacks", "executeloc"),
    "scriptTOP": ("callbacks",), "scriptCHOP": ("callbacks",), "scriptSOP": ("callbacks",),
    "outTOP": (), "outCHOP": (), "outSOP": (), "inTOP": (), "inCHOP": (),
    "resolutionTOP": ("outputresolution", "resolutionw", "resolutionh"),
    "parameterexecuteDAT": ("active", "op", "pars", "custom", "builtin", "valuechange", "onpulse"),
    "executeDAT": ("active", "start", "framestart"), "baseCOMP": (),
}


class Par:
    def __init__(self, owner, name, val=None, custom=False, kind=""):
        self.__dict__.update(owner=owner, name=name, _val=val, custom=custom, kind=kind, min=0, max=1, clampMin=False,
                             clampMax=False)

    def eval(self):
        return self._val

    def destroy(self):
        self.owner.customPars.remove(self)
        del self.owner.par.__dict__[self.name]

    @property
    def val(self):
        return self._val

    @val.setter
    def val(self, v):
        if self.kind == "Int":
            v = int(v)
        if self.clampMin:
            v = max(self.min, v)
        if self.clampMax:
            v = min(self.max, v)
        if self.kind == "Menu" and v not in self.menuNames:
            raise ValueError(f"{v!r} steht nicht im Menü")
        old, self.__dict__["_val"] = self._val, v
        if old != v:
            self.owner.par_changed(self, old)


class Pars:
    def __init__(self, owner):
        self.__dict__["_owner"] = owner

    def __setattr__(self, name, v):
        if name not in self.__dict__:
            raise AttributeError(f"{self._owner.type} hat keinen Parameter {name}")
        self.__dict__[name].val = v


class Page:
    def __init__(self, comp, name):
        self.comp, self.name = comp, name

    def _append(self, kind, name, label=None):
        if not re.fullmatch(r"[A-Z][a-z0-9]*", name):
            raise ValueError(f"ungültiger Name {name}")
        if name in self.comp.par.__dict__:
            raise ValueError(f"{name} gibt es schon")
        p = Par(self.comp, name, {"Str": "", "Toggle": False, "Menu": None}.get(kind, 0), True, kind)
        self.comp.par.__dict__[name] = p
        self.comp.customPars.append(p)
        return [p]

    def __getattr__(self, attr):
        if attr in ("appendStr", "appendInt", "appendFloat", "appendToggle", "appendMenu", "appendPulse"):
            return lambda name, label=None: self._append(attr[6:], name, label)
        raise AttributeError(attr)


class Chan(list):
    def __init__(self, name):
        super().__init__([0.0])
        self.name = name

    def eval(self):
        return self[0]


class Op:
    def __init__(self, td, kind, name, parent=None):
        self.td, self.type, self.name, self.parent = td, kind, name, parent
        self.path = (parent.path if parent else "") + "/" + name
        self.par, self.children, self.customPars, self.customPages, self.storage = Pars(self), {}, [], [], {}
        for p in NODE_PARS[kind]:
            self.par.__dict__[p] = Par(self, p)
        self.outputConnectors, self.inputs, self._text, self._module = [self], [], "", None
        self.channels, self.polys, self.points, self.warnings, self.loaded = [], [], [], [], None
        self.pointAttribs = types.SimpleNamespace(create=lambda name: None)
        self.socket = None

    # ---- network
    def op(self, name):
        return self.children.get(name)

    def create(self, kind, name, initialize=True):
        assert name not in self.children
        o = self.children[name] = Op(self.td, kind, name, self)
        return o

    def connect(self, other):
        other.inputs.append(self)

    def appendCustomPage(self, name):
        self.customPages.append(Page(self, name))
        return self.customPages[-1]

    def store(self, key, v):
        self.storage[key] = v

    def fetch(self, key, default=None, search=True):
        return self.storage.get(key, default)

    def par_changed(self, par, old):
        if self.type == "websocketDAT" and par.name == "active":
            self.td.on_active(self, par.eval())
        watch = self.children.get("watch_pars")
        if par.custom and watch is not None and watch.text:
            self.td.queue.append(lambda: watch.module.onValueChange(par, old))

    # ---- DAT
    @property
    def text(self):
        return self._text

    @text.setter
    def text(self, t):
        self._text, self._module = t, None

    @property
    def module(self):
        if self._module is None:
            m = types.ModuleType(self.name)
            m.__dict__.update(mod=lambda name: self.parent.op(name).module, parent=lambda: self.parent, me=self)
            exec(compile(self._text, self.path, "exec"), m.__dict__)
            self._module = m
        return self._module

    def sendText(self, t):
        self.socket.send(t)

    def sendBinary(self, b):
        self.socket.send(bytes(b))

    # ---- cooking
    def cook(self, force=False):
        self.warnings = []
        self.parent.op(self.par.callbacks.eval()).module.onCook(self)

    def addWarning(self, t):
        self.warnings.append(t)

    def loadByteArray(self, ext, data):
        assert ext in (".png", ".jpg") and isinstance(data, (bytes, bytearray))
        self.loaded = (ext, data)
        return True

    def saveByteArray(self, ext, quality=1.0):
        return bytearray(self.td.picture)

    def clear(self):
        self.channels, self.polys, self.points = [], [], []

    def appendChan(self, name):
        self.channels.append(Chan(name))
        return self.channels[-1]

    def chans(self):
        return self.channels

    @property
    def numChans(self):
        return len(self.channels)

    def appendPoly(self, n, closed=True, addPoints=True):
        poly = [types.SimpleNamespace(point=types.SimpleNamespace()) for _ in range(n)]
        self.polys.append((poly, closed))
        return poly


def make_td(on_active, picture=b""):
    td = types.ModuleType("td")
    for kind in NODE_PARS:
        setattr(td, kind, kind)
    td.queue, td.on_active, td.picture = [], on_active, picture
    root = Op(td, "baseCOMP", "project1")
    td.op = lambda path: root if path == "/project1" else None
    td.root = root
    return td
