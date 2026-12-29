"""Colour management: profiles, soft proof, colours the paper cannot show, CMYK with a limited amount of ink."""
from __future__ import annotations

import io
import os
import struct
import sys
import urllib.request
from functools import lru_cache
from pathlib import Path

import numpy as np

from . import PrintJobError

BUNDLED = Path(__file__).parent / "profiles"
REGISTRY = "https://registry.color.org/profile-registry/profiles/"
# press profiles: id → file, title, printing condition for the output intent, name inside the profile
PRESS = {
    "fogra51": {"file": "PSOcoated_v3.icc", "title": "Gestrichenes Papier (PSO Coated v3, FOGRA51)", "condition": "FOGRA51",
                "name": "PSO Coated v3", "fetch": True},
    "fogra52": {"file": "PSOuncoated_v3_FOGRA52.icc", "title": "Naturpapier (PSO Uncoated v3, FOGRA52)",
                "condition": "FOGRA52", "name": "PSO Uncoated v3", "fetch": True},
    "fogra39": {"file": "FOGRA39L_coated.icc", "title": "Gestrichenes Papier (FOGRA39, älterer Standard)", "condition": "FOGRA39",
                "name": "FOGRA39", "fetch": False},
    "fogra47": {"file": "FOGRA47L_uncoated.icc", "title": "Naturpapier (FOGRA47, älterer Standard)", "condition": "FOGRA47",
                "name": "FOGRA47", "fetch": False},
}
INTENTS = {"relativ": 1, "perzeptiv": 0}
SPACES = {"srgb": "sRGB", "adobe": "Adobe RGB (1998)"}
INK_LIMIT = 300                                      # percent, sum of all four inks
MAX_PROFILE = 20 * 1024 * 1024


def _cms():
    try:
        from PIL import ImageCms
        ImageCms.createProfile("sRGB")
        return ImageCms
    except Exception:                                # noqa: BLE001 – Pillow without littlecms
        raise PrintJobError("Diese Pillow-Version kann keine Farbprofile. Bitte neu installieren: pip install -U Pillow") from None


# ---------------------------------------------------------------------------- our own RGB profiles
_TO_XYZ = {"srgb": ((0.4360747, 0.3850649, 0.1430804), (0.2225045, 0.7168786, 0.0606169), (0.0139322, 0.0971045, 0.7141733)),
           "adobe": ((0.6097559, 0.2052401, 0.1492240), (0.3111242, 0.6256560, 0.0632197), (0.0194811, 0.0608902, 0.7448387))}
ADOBE_GAMMA = 563 / 256
D50 = (0.9642, 1.0, 0.8249)


def srgb_decode(v):
    v = np.asarray(v, np.float32)
    return np.where(v <= 0.04045, v / 12.92, ((v + 0.055) / 1.055) ** 2.4)


@lru_cache(maxsize=4)
def rgb_profile(space: str = "srgb") -> bytes:
    """A small ICC version 2 profile. Every program reads it, also old printing software."""
    def s15(v):
        return struct.pack(">i", round(v * 65536))

    def xyz(v):
        return b"XYZ \0\0\0\0" + b"".join(map(s15, v))
    name = "sRGB IEC61966-2.1 (plotart)" if space == "srgb" else "Compatible with Adobe RGB (1998)"
    raw = name.encode("ascii")
    desc = b"desc\0\0\0\0" + struct.pack(">I", len(raw) + 1) + raw + b"\0" + b"\0" * (4 + 4 + 2 + 1 + 67)
    if space == "srgb":
        table = np.round(srgb_decode(np.linspace(0, 1, 1024)) * 65535).astype(">u2").tobytes()
        curve = b"curv\0\0\0\0" + struct.pack(">I", 1024) + table
    else:
        curve = b"curv\0\0\0\0" + struct.pack(">IH", 1, round(ADOBE_GAMMA * 256))
    m = _TO_XYZ[space]
    tags = [(b"desc", desc), (b"cprt", b"text\0\0\0\0Public Domain\0"), (b"wtpt", xyz(D50)),
            *((n, xyz([row[i] for row in m])) for i, n in enumerate((b"rXYZ", b"gXYZ", b"bXYZ"))), (b"rTRC", curve)]
    offset, body, table = 128 + 4 + 12 * (len(tags) + 2), b"", b""
    for tag, data in tags:
        data += b"\0" * (-len(data) % 4)
        table += tag + struct.pack(">II", offset + len(body), len(data))
        if tag == b"rTRC":                           # all channels share one curve
            for other in (b"gTRC", b"bTRC"):
                table += other + struct.pack(">II", offset + len(body), len(data))
        body += data
    size = offset + len(body)
    head = struct.pack(">I4sI4s4s4s6H4s4sI4s4sQI", size, b"\0" * 4, 0x02100000, b"mntr", b"RGB ", b"XYZ ",
                       2026, 1, 1, 0, 0, 0, b"acsp", b"\0" * 4, 0, b"\0" * 4, b"\0" * 4, 0, 0) + b"".join(map(s15, D50))
    head = head.ljust(128, b"\0")
    return head + struct.pack(">I", len(tags) + 2) + table + body


def srgb_to(space: str, rgb):
    """sRGB (0–1, float) → the same colours in another RGB space."""
    if space == "srgb":
        return rgb
    m = np.linalg.inv(np.array(_TO_XYZ[space])) @ np.array(_TO_XYZ["srgb"])
    return np.clip(srgb_decode(rgb) @ m.T.astype(np.float32), 0, 1) ** np.float32(1 / ADOBE_GAMMA)


def srgb_to_lab(rgb):
    xyz = srgb_decode(rgb) @ np.array(_TO_XYZ["srgb"], np.float32).T / np.array(D50, np.float32)
    f = np.where(xyz > 216 / 24389, np.cbrt(xyz), (xyz * 24389 / 27 + 16) / 116)
    return np.stack([116 * f[..., 1] - 16, 500 * (f[..., 0] - f[..., 1]), 200 * (f[..., 1] - f[..., 2])], -1)


def delta_e(lab1, lab2):
    """CIEDE2000, the usual measure for a visible difference between two colours."""
    l1, a1, b1 = np.moveaxis(np.asarray(lab1, np.float64), -1, 0)
    l2, a2, b2 = np.moveaxis(np.asarray(lab2, np.float64), -1, 0)
    c7 = ((np.hypot(a1, b1) + np.hypot(a2, b2)) / 2) ** 7
    g = 0.5 * (1 - np.sqrt(c7 / (c7 + 25.0 ** 7)))
    a1, a2 = a1 * (1 + g), a2 * (1 + g)
    c1, c2 = np.hypot(a1, b1), np.hypot(a2, b2)
    h1, h2 = np.degrees(np.arctan2(b1, a1)) % 360, np.degrees(np.arctan2(b2, a2)) % 360
    dh = (h2 - h1 + 180) % 360 - 180
    grey = c1 * c2 == 0
    dh = np.where(grey, 0, dh)
    hm = np.where(grey, h1 + h2, (h1 + dh / 2) % 360)
    lm, cm = (l1 + l2) / 2, (c1 + c2) / 2
    t = 1 - .17 * np.cos(np.radians(hm - 30)) + .24 * np.cos(np.radians(2 * hm)) \
        + .32 * np.cos(np.radians(3 * hm + 6)) - .2 * np.cos(np.radians(4 * hm - 63))
    sl = 1 + .015 * (lm - 50) ** 2 / np.sqrt(20 + (lm - 50) ** 2)
    sc, sh = 1 + .045 * cm, 1 + .015 * cm * t
    rt = -2 * np.sqrt(cm ** 7 / (cm ** 7 + 25.0 ** 7)) * np.sin(np.radians(60 * np.exp(-((hm - 275) / 25) ** 2)))
    x, y, z = (l2 - l1) / sl, (c2 - c1) / sc, 2 * np.sqrt(c1 * c2) * np.sin(np.radians(dh / 2)) / sh
    return np.sqrt(np.maximum(0, x * x + y * y + z * z + rt * y * z))


# ---------------------------------------------------------------------------- finding profiles
def profile_folders(own: str | Path | None) -> list[Path]:
    """The folder of the project first, then the ones of the system, where printer drivers put their paper profiles."""
    home = Path.home()
    if sys.platform == "win32":
        system = [Path(os.environ.get("WINDIR", r"C:\Windows")) / "System32/spool/drivers/color"]
    elif sys.platform == "darwin":
        system = [home / "Library/ColorSync/Profiles", Path("/Library/ColorSync/Profiles"), Path("/Library/Printers")]
    else:
        system = [home / ".local/share/icc", home / ".color/icc", Path("/usr/share/color/icc")]
    return [*([Path(own)] if own else []), *system]


def read_header(data: bytes) -> dict | None:
    """Class and colour space of an ICC profile, None if it is none."""
    if len(data) < 132 or data[36:40] != b"acsp":
        return None
    return {"class": data[12:16].decode("latin-1").strip(), "space": data[16:20].decode("latin-1").strip()}


def _describe(path: Path) -> str:
    cms = _cms()
    return (cms.ImageCmsProfile(io.BytesIO(path.read_bytes())).profile.profile_description or path.stem).strip() or path.stem


@lru_cache(maxsize=8)
def _scan(folder: str, _stamp: float) -> tuple:
    found = []
    for n, p in enumerate(sorted(Path(folder).rglob("*"))):
        if n > 5000 or len(found) >= 300:
            break
        if p.suffix.lower() not in (".icc", ".icm") or not p.is_file():
            continue
        try:
            with open(p, "rb") as f:
                head = read_header(f.read(132))
            if head and head["class"] == "prtr" and head["space"] in ("RGB", "CMYK"):
                found.append({"id": f"datei:{p}", "title": _describe(p), "space": head["space"]})
        except Exception:                            # noqa: BLE001 – unreadable or broken profile
            continue
    return tuple(found)


def list_profiles(own: str | Path | None = None) -> list[dict]:
    """Everything one can choose. ready=False: has to be fetched first."""
    out = [{"id": k, "title": v["title"], "space": "CMYK", "ready": _press_file(k, own) is not None, "fetch": v["fetch"]}
           for k, v in PRESS.items()]
    known = {v["file"].lower() for v in PRESS.values()}
    seen = set()
    for folder in profile_folders(own):
        if not folder.is_dir():
            continue
        mine = bool(own) and folder == Path(own)
        for p in _scan(str(folder), folder.stat().st_mtime):
            name = Path(p["id"][6:]).name.lower()
            if name not in known and p["title"] not in seen:
                seen.add(p["title"])
                out.append({**p, "ready": True, "fetch": False, "own": mine})
    return out


def _press_file(key: str, own) -> Path | None:
    for folder in (BUNDLED, *profile_folders(own)):
        if (p := folder / PRESS[key]["file"]).is_file():
            return p
    return None


class Profile:
    def __init__(self, data: bytes, title: str, condition: str | None = None):
        head = read_header(data)
        if head is None or head["space"] not in ("RGB", "CMYK"):
            raise PrintJobError("Das ist kein brauchbares Farbprofil (ICC für RGB oder CMYK)")
        self.data, self.title, self.condition, self.space = data, title, condition, head["space"]
        try:
            self.cms = _cms().ImageCmsProfile(io.BytesIO(data))
        except OSError:
            raise PrintJobError(f"Das Farbprofil „{title}“ ist beschädigt") from None


def load_profile(key: str | None, own: str | Path | None = None) -> Profile | None:
    if not key or key == "keines":
        return None
    if key in PRESS:
        path = _press_file(key, own)
        if path is None:
            raise PrintJobError(f"Das Profil „{PRESS[key]['name']}“ ist noch nicht da. Bitte zuerst „Profil holen“ drücken "
                                f"oder die Datei von https://registry.color.org/profile-registry/ laden.")
        return Profile(path.read_bytes(), PRESS[key]["title"], PRESS[key]["condition"])
    path = Path(key.removeprefix("datei:"))
    allowed = [f.resolve() for f in profile_folders(own)]
    if path.suffix.lower() not in (".icc", ".icm") or not path.is_file():
        raise PrintJobError(f"Farbprofil „{path.name}“ nicht gefunden")
    if key.startswith("datei:") and not any(path.resolve().is_relative_to(f) for f in allowed):
        raise PrintJobError("Farbprofile müssen im Profil-Ordner liegen")
    return Profile(path.read_bytes(), _describe(path))


def add_profile(data: bytes, name: str, own: str | Path) -> dict:
    """Store a profile, e.g. the one the lab offers for its paper."""
    if len(data) > MAX_PROFILE:
        raise PrintJobError("Das Profil ist zu groß (höchstens 20 MB)")
    Profile(data, name)                              # raises if it is none
    if read_header(data)["class"] != "prtr":
        raise PrintJobError("Das ist ein Profil für Bildschirme oder Kameras. Gebraucht wird eines für Drucker und Papier.")
    stem = "".join(c if c.isalnum() or c in " -_." else "_" for c in Path(name.replace("\\", "/")).stem).strip(" .") or "profil"
    path = Path(own) / f"{stem}.icc"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    _scan.cache_clear()
    return {"id": f"datei:{path}", "title": _describe(path)}


def fetch_profile(key: str, own: str | Path) -> dict:
    """Load a press profile from the ICC registry. The ECI allows using and embedding them, but not passing them on."""
    if key not in PRESS or not PRESS[key]["fetch"]:
        raise PrintJobError("Dieses Profil gibt es nicht zum Herunterladen")
    spec = PRESS[key]
    try:
        with urllib.request.urlopen(REGISTRY + spec["file"], timeout=60) as r:
            data = r.read(MAX_PROFILE + 1)
    except OSError as exc:
        raise PrintJobError(f"Das Profil ließ sich nicht laden ({exc}). Von Hand geht es über "
                            f"https://registry.color.org/profile-registry/, danach „Eigenes Profil“.") from None
    head = read_header(data)
    if not head or head["space"] != "CMYK" or len(data) > MAX_PROFILE:
        raise PrintJobError("Von der Profil-Seite kam keine passende Datei. Bitte später noch einmal versuchen.")
    Path(own).mkdir(parents=True, exist_ok=True)
    (Path(own) / spec["file"]).write_bytes(data)
    _scan.cache_clear()
    return {"id": key, "title": spec["title"]}


# ---------------------------------------------------------------------------- proof and conversion
@lru_cache(maxsize=1)
def _srgb_cms():
    return _cms().ImageCmsProfile(io.BytesIO(rgb_profile("srgb")))


def soft_proof(image, profile: Profile, intent: str = "relativ", paper: bool = False):
    """How the print will look on screen. paper=True also shows the colour of the paper and its weaker black."""
    cms = _cms()
    # first intent: picture → paper, as when converting for real; second: paper → screen, absolute keeps the paper white
    t = cms.buildProofTransform(_srgb_cms(), _srgb_cms(), profile.cms, "RGB", "RGB", renderingIntent=INTENTS[intent],
                                proofRenderingIntent=3 if paper else 1, flags=cms.Flags.SOFTPROOFING | cms.Flags.BLACKPOINTCOMPENSATION)
    return cms.applyTransform(image.convert("RGB"), t)


VISIBLE = 5.0                                        # ΔE2000 from which a change is obvious side by side


def lost_colours(image, profile: Profile):
    """Mask of the pixels whose colour visibly changes in print, and their share (0–1).

    There and back with black point compensation: that every black is weaker on paper is normal and not worth a warning."""
    cms, rgb = _cms(), image.convert("RGB")
    bpc, mode = cms.Flags.BLACKPOINTCOMPENSATION, profile.space
    there = cms.applyTransform(rgb, cms.buildTransform(_srgb_cms(), profile.cms, "RGB", mode, renderingIntent=1, flags=bpc))
    back = cms.applyTransform(there, cms.buildTransform(profile.cms, _srgb_cms(), mode, "RGB", renderingIntent=1, flags=bpc))
    a, b = (np.asarray(v, np.float32) / 255 for v in (rgb, back))
    mask = delta_e(srgb_to_lab(a), srgb_to_lab(b)) > VISIBLE
    return mask, float(mask.mean())


def limit_ink(cmyk, limit: float = INK_LIMIT):
    """Reduce cyan, magenta and yellow where the inks add up to more than the paper takes; black stays."""
    a = cmyk.astype(np.float32)
    top = limit * 2.55
    cmy = a[..., :3].sum(-1)
    over = cmy + a[..., 3] > top
    if not over.any():
        return cmyk
    k = np.where(over, np.maximum(0, top - a[..., 3]) / np.maximum(cmy, 1), 1)
    a[..., :3] = np.floor(a[..., :3] * k[..., None])
    return a.astype(np.uint8)


class ToCmyk:
    """sRGB 8 bit → CMYK 8 bit (255 = full ink)."""

    def __init__(self, profile: Profile, intent: str = "relativ", limit: float = INK_LIMIT):
        if profile.space != "CMYK":
            raise PrintJobError("Für die Druckerei wird ein CMYK-Profil gebraucht, dieses ist für einen RGB-Drucker")
        cms = _cms()
        self.t = cms.buildTransform(_srgb_cms(), profile.cms, "RGB", "CMYK", renderingIntent=INTENTS[intent],
                                    flags=cms.Flags.BLACKPOINTCOMPENSATION)
        self.cms, self.limit = cms, limit

    def __call__(self, rgb, limited: bool = True):
        from PIL import Image
        a = np.asarray(self.cms.applyTransform(Image.fromarray(np.ascontiguousarray(rgb)), self.t))
        return limit_ink(a, self.limit) if limited else a


def brighten(rgb, percent: float):
    """Lift the midtones, black and white stay. Prints look darker than a lit screen."""
    return rgb if not percent else np.clip(rgb, 0, 1) ** np.float32(1 - percent / 100)
