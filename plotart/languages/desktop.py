"""Commands of the desktop server for the languages: Processing with its libraries, OpenSCAD, openFrameworks.

Every command gets the request and the folder with the user's files (``daten``); an error is a plain German text.
"""
from __future__ import annotations

import base64
from pathlib import Path


def _frames(r: dict, fps: int = 30) -> dict:
    from .processing import frames_as_svg
    return {"frames": [{"svg": s, "clears": True} for s in frames_as_svg(r["frames"])], "width": r["width"],
            "height": r["height"], "fps": r.get("fps", fps), "log": r["log"], "ms": r["ms"],
            "params": r.get("params", []), "sketch_error": r["error"]}


# ---------------------------------------------------------------------------- Processing
def pde_run(req: dict, assets: Path) -> dict:
    from . import pde_libs
    from .processing import find_processing, run_pde
    source, example = req.get("source", ""), None
    if find_processing() is not None:
        lacking = [m for m in pde_libs.missing(source) if m["id"]]
        if lacking:                                      # known, so the Studio can offer to install them
            first = lacking[0]
            return {"frames": [], "log": "", "params": [], "missing_libs": lacking, "sketch_error": {
                "line": first["line"], "message": f"Die Bibliothek „{first['name']}“ fehlt ({first['package']})."}}
    if req.get("example"):
        example = pde_libs.example_dir(req["example"].get("lib", ""), req["example"].get("path", ""))
    return _frames(run_pde(source, req.get("frames"), int(req.get("seed") or 1), assets=assets, example=example))


def pde_libs_list(req: dict, assets: Path) -> dict:
    from . import pde_libs
    from .processing import find_processing
    result = {"installed": pde_libs.installed(), "folder": str(pde_libs.sketchbook() / "libraries"),
              "processing": find_processing() is not None, "all": [], "error_list": None}
    try:
        known = pde_libs.packages()
        result["all"] = [{**{k: e.get(k) for k in ("id", "name", "sentence", "authors", "url", "version", "download", "categories")},
                          "packages": known.get(str(e["id"]), {}).get("packages", [])} for e in pde_libs.catalogue(bool(req.get("refresh")))]
    except pde_libs.LibraryError as exc:                 # offline: installed ones still work
        result["error_list"] = str(exc)
    return result


def pde_lib_install(req: dict, assets: Path) -> dict:
    from . import pde_libs
    return pde_libs.install(req.get("id", ""))


def pde_lib_status(req: dict, assets: Path) -> dict:
    from . import pde_libs
    return dict(pde_libs.STATUS)


def pde_lib_remove(req: dict, assets: Path) -> dict:
    from . import pde_libs
    return pde_libs.remove(req.get("name", ""))


def pde_lib_imports(req: dict, assets: Path) -> dict:
    from . import pde_libs
    return {"imports": pde_libs.import_lines([str(req.get("name", ""))])}


def pde_lib_examples(req: dict, assets: Path) -> dict:
    from . import pde_libs
    if req.get("path") is not None:
        return pde_libs.load_example(req.get("name", ""), req["path"])
    return {"examples": pde_libs.list_library_examples(req.get("name", ""))}


# ---------------------------------------------------------------------------- OpenSCAD and openFrameworks
def scad_status(req: dict, assets: Path) -> dict:
    from .scad import status
    return status()


def scad_run(req: dict, assets: Path) -> dict:
    from .scad import run_openscad
    return run_openscad(req.get("source", ""), [str(d) for d in req.get("defines") or []], assets, req.get("kind") or "off")


def of_status(req: dict, assets: Path) -> dict:
    from .openframeworks import status
    return status()


def of_run(req: dict, assets: Path) -> dict:
    from .openframeworks import run_of
    return _frames(run_of(req.get("source", ""), req.get("params") or {}, int(req.get("seed") or 1), req.get("frames"), assets=assets))


# ---------------------------------------------------------------------------- the user's files for sketches in the browser
def asset_get(req: dict, assets: Path) -> dict:
    name = Path(str(req.get("name", ""))).name
    path = assets / name
    if not name or name.startswith(".") or not path.is_file():
        return {"error": f"daten/{name} gibt es nicht"}
    return {"name": name, "data": base64.b64encode(path.read_bytes()).decode("ascii")}


COMMANDS = {f.__name__: f for f in (pde_run, pde_libs_list, pde_lib_install, pde_lib_status, pde_lib_remove, pde_lib_imports,
                                    pde_lib_examples, scad_status, scad_run, of_status, of_run, asset_get)}


def run_command(cmd: str, req: dict, assets: Path) -> dict:
    from .openframeworks import OFError
    from .pde_libs import LibraryError
    from .processing import ProcessingError
    from .scad import ScadError
    try:
        return COMMANDS[cmd](req, Path(assets))
    except (ProcessingError, LibraryError, ScadError, OFError) as exc:
        return {"error": str(exc)}
