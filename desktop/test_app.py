"""Prüft den fertigen Installer auf einem echten Windows: installieren, bedienen, aktualisieren, schließen, deinstallieren.

    pip install playwright Pillow
    python desktop/test_app.py desktop/build/plotart-setup.exe bilder/

Nur für Test-Rechner (GitHub Actions): Am Ende ist plotart wieder deinstalliert.
"""
from __future__ import annotations

import hashlib
import http.server
import json
import os
import subprocess
import sys
import threading
import time
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from PIL import ImageGrab
from playwright.sync_api import sync_playwright

from plotart.setup_check import PROGRAMS

SETUP, SHOTS = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()
LOCAL = Path(os.environ["LOCALAPPDATA"])
APP = LOCAL / "Programs/plotart"
DATA = LOCAL / "plotart"
CDP = 9333


def step(text):
    print(f"\n=== {text}", flush=True)


def until(what, fn, seconds=60):
    end, last = time.time() + seconds, None
    while time.time() < end:
        try:
            if r := fn():
                return r
        except Exception as exc:  # noqa: BLE001 – noch nicht so weit
            last = exc
        time.sleep(0.5)
    shot("fehler")
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{CDP}/json/list", timeout=5) as r:
            print("Offene Seiten:", [(p["type"], p["url"][:120]) for p in json.load(r)])
    except OSError as exc:
        print("Keine Liste der offenen Seiten:", exc)
    for log in DATA.glob("plotart*.log"):
        print(f"--- {log.name}\n{log.read_text(encoding='utf-8', errors='replace')[-6000:]}")
    raise SystemExit(f"Nicht eingetreten: {what} ({last})")


def shot(name):
    try:
        ImageGrab.grab().save(SHOTS / f"{name}.png")
    except OSError as exc:
        print("Kein Bildschirmfoto:", exc)


def processes() -> list[str]:
    """Alles, was aus dem Programmordner läuft."""
    out = subprocess.run(["powershell", "-NoProfile", "-Command",
                          "Get-CimInstance Win32_Process | Where-Object ExecutablePath | ForEach-Object { $_.ExecutablePath }"],
                         capture_output=True, text=True).stdout
    return [x for x in out.splitlines() if x.lower().startswith(str(APP).lower())]


class GitHub(http.server.BaseHTTPRequestHandler):
    """Meldet eine Version 99.0.0; ihr Installer ist derselbe wie der geprüfte."""
    def log_message(self, *a):
        pass

    def do_GET(self):
        data = SETUP.read_bytes()
        if self.path != "/setup":
            data = json.dumps({"tag_name": "v99.0.0", "name": "99.0.0 – Prüfung", "assets": [{
                "name": "plotart-setup.exe", "size": len(data), "digest": "sha256:" + hashlib.sha256(data).hexdigest(),
                "browser_download_url": f"http://127.0.0.1:{self.server.server_address[1]}/setup"}]}).encode()
        self.send_response(200)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)


def main():
    SHOTS.mkdir(parents=True, exist_ok=True)
    github = http.server.ThreadingHTTPServer(("127.0.0.1", 0), GitHub)
    threading.Thread(target=github.serve_forever, daemon=True).start()
    os.environ.update(PLOTART_APP_TEST_PORT=str(CDP),
                      PLOTART_UPDATE_URL=f"http://127.0.0.1:{github.server_address[1]}/latest",
                      PYTHONHOME=r"C:\gibt\es\nicht", PYTHONPATH=r"C:\auch\nicht")      # ein kaputtes anderes Python darf nicht stören

    step("Installieren")
    t = time.time()
    subprocess.run([SETUP, "/VERYSILENT", "/SUPPRESSMSGBOXES", "/NORESTART", "/TASKS=desktopicon"], check=True, timeout=600)
    size = sum(p.stat().st_size for p in APP.rglob("*") if p.is_file())
    print(f"{time.time() - t:.0f} s, {size / 1e6:.0f} MB installiert")
    links = [Path(os.environ["APPDATA"]) / "Microsoft/Windows/Start Menu/Programs/plotart.lnk", Path.home() / "Desktop/plotart.lnk"]
    for p in (APP / "plotart.exe", APP / "python/python.exe", *links):
        assert p.is_file(), p

    root, installed = Path(__file__).resolve().parent.parent / "plotart", APP / "python/Lib/site-packages/plotart"
    missing = [str(p.relative_to(root)) for p in root.rglob("*")
               if p.is_file() and "__pycache__" not in p.parts and not (installed / p.relative_to(root)).is_file()]
    assert not missing, f"Fehlt im Installer: {missing}"

    with sync_playwright() as pw:
        def studio():
            browser = pw.chromium.connect_over_cdp(f"http://127.0.0.1:{CDP}")
            page = next(p for c in browser.contexts for p in c.pages if p.url.startswith("http://localhost:") and "ausgabe" not in p.url)
            page.wait_for_function("() => document.body.dataset.area && document.querySelector('#svgView svg')", timeout=20000)
            page.evaluate("() => Areas.go('arbeiten')")                              # das Programm beginnt mit der Startseite
            return page

        def call(page, cmd, body=None):
            return page.evaluate("([c, b]) => backend.call(c, b)", [cmd, body or {}])

        step("Starten")
        t = time.time()
        subprocess.Popen([APP / "plotart.exe"])
        page = until("Studio sichtbar", studio)
        print(f"nach {time.time() - t:.1f} s bereit")
        time.sleep(2)
        shot("1-start")
        page.screenshot(path=SHOTS / "2-studio.png")
        info = call(page, "desktop_info")
        print(info)
        assert info["app"] and info["python"].startswith("3.13."), info
        sketches = Path(info["skizzen"])
        assert sketches.is_dir() and "plotart" in str(sketches), sketches

        step("Alle Pakete lassen sich laden")
        r = call(page, "sketch_run", {"source": "import PIL, numpy, imageio_ffmpeg, shapely, moderngl, wgpu, serial, SpoutGL\n"
                                               "from PIL import ImageCms\nsize(80, 80)\nprint('PAKETE DA', imageio_ffmpeg.get_ffmpeg_version())"})
        print(r.get("log"), r.get("sketch_error"))
        assert "PAKETE DA" in str(r.get("log")), r
        for name in ("120_gpu_partikel_stroemung", "33_shader_plasma"):           # ohne Grafikkarte zählt nur eine klare Antwort
            source = (APP / f"python/Lib/site-packages/plotart/sketch/examples/{name}.py").read_text(encoding="utf-8")
            r = call(page, "sketch_run", {"source": source})
            print(name, "→", r.get("log"), r.get("sketch_error"))
            assert "No module named" not in str(r), "Ein Paket fehlt im Installer"

        step("Ein Beispiel anklicken: Code, Regler, Titel und Bild wechseln")
        def work():
            return page.evaluate("""() => ({ code: getCode(), specs: JSON.stringify(state.specs), params: $("params").innerText, title: Werke.label(),
                image: $("svgView").querySelector("svg")?.outerHTML.length || 0, stale: $("sheet").classList.contains("stale") })""")

        def pick(number):
            page.evaluate("() => { Areas.go('arbeiten'); UI.openGallery(exampleLists(), 'python', loadExample, exampleThumb); }")
            page.fill("#galSearch", str(number))
            page.click("#galGrid .tile")
            want = page.evaluate("n => exampleLists().python.find(e => UI.nr(e) === n).source", number)

            def ready():
                w = work()
                return w if w["code"] == want and w["image"] and not w["stale"] and w["specs"] != "[]" else None
            return until(f"Beispiel {number} gezeichnet", ready, 90)

        one, two = pick(3), pick(44)
        print(one["title"], "|", two["title"], "|", two["params"][:120].replace("\n", " "))
        assert "Nr. 3 " in one["title"] and "Nr. 44 " in two["title"], (one["title"], two["title"])
        for part in ("code", "specs", "params"):
            assert one[part] != two[part], part
        page.screenshot(path=SHOTS / "3-beispiel.png")

        step("Speichern und Video exportieren")
        source = "size(320, 240)\n\ndef draw():\n    background('#1d1f22')\n    fill('#ffcf33')\n    circle(160 + 80 * cos(t * TAU), 120, 60)\n"
        call(page, "sketch_file_save", {"name": "Prüfung äöü", "source": source})
        assert (sketches / "Prüfung äöü.py").is_file()
        job = call(page, "export_start", {"source": source, "format": "mp4", "name": "pruefung", "seed": 1, "frames": 20, "fps": 20})
        job = until("Video fertig", lambda: (s := call(page, "export_status", {"id": job["id"]}))["state"] != "running" and s)
        assert job["state"] == "done" and job["bytes"] > 1000, job
        print(job["file"], job["bytes"], "Byte in", info["exporte"])

        step("Zweites Fenster (Ausgabe)")
        page.evaluate("(s) => { setCode(s); run(0); }", source)
        page.wait_for_function("() => state.animated", timeout=20000)
        page.evaluate("() => $('tlOut').click()")
        until("Ausgabefenster meldet sich beim Studio", lambda: page.evaluate("() => out.viewers") > 0)
        time.sleep(2)
        shot("3-ausgabe")

        step("Zweiter Start öffnet eine Projektdatei im selben Fenster")
        packed = call(page, "project_pack", {"source": "size(90, 90)\nbackground('teal')", "seed": 3, "params": {}, "lang": "python", "title": "Prüfprojekt"})
        import base64
        project = Path(os.environ["RUNNER_TEMP"] if "RUNNER_TEMP" in os.environ else os.environ["TEMP"]) / "Prüf projekt.plotart"
        project.write_bytes(base64.b64decode(packed["zip_base64"]))
        os.startfile(project)                                                      # wie ein Doppelklick
        page.wait_for_selector("dialog[open] .primary", timeout=20000)
        shot("4-projekt")
        assert sum(x.lower().endswith("plotart.exe") for x in processes()) == 1, processes()

        def opened():
            if "teal" in page.evaluate("() => getCode()"):
                return True
            page.click("dialog[open] .primary", timeout=1500)                      # öffnen, dann vielleicht „Änderungen verwerfen?“
        until("Projekt geöffnet", opened, 30)

        step("Einrichtung: prüfen und ein Programm über winget installieren")
        s = call(page, "setup_status")
        print([(p["key"], p["state"], p.get("found")) for p in s["programs"]], "winget:", s["winget"])
        assert all(p["version"] for p in s["parts"]), s["parts"]
        print(call(page, "setup_graphics"))
        assert s["winget"], "winget fehlt auf dem Testrechner"
        for key, p in PROGRAMS.items():
            if p["winget"]:
                r = subprocess.run(["winget", "show", "--id", p["winget"], "--exact", "--source", "winget", "--disable-interactivity"],
                                   capture_output=True, text=True, encoding="utf-8", errors="replace", stdin=subprocess.DEVNULL)
                assert r.returncode == 0, (p["winget"], r.stdout[-500:])
        page.evaluate("() => Setup.open('einrichtung', 'openscad')")
        page.wait_for_selector("#su-openscad.found", timeout=60000)
        shot("4b-einrichtung")
        call(page, "setup_install", {"key": "openscad"})
        t = until("OpenSCAD installiert", lambda: (t := call(page, "setup_task"))["state"] != "running" and t, 300)
        assert t["state"] == "done", t
        assert call(page, "setup_status", {"key": "openscad"})["program"]["state"] == "ok"
        page.evaluate("() => Areas.go('arbeiten')")

        step("Paket suchen und hinzufügen")
        page.evaluate("() => { setCode('import colorcet\\nsize(50, 50)'); Setup.open('pakete'); }")
        page.click(".su-need [data-pack=colorcet]", timeout=30000)
        page.click("dialog[open] .primary", timeout=30000)
        page.wait_for_selector(".su-need", state="detached", timeout=120000)
        shot("4c-pakete")
        page.evaluate("() => Areas.go('arbeiten')")
        r = call(page, "sketch_run", {"source": "import colorcet\nsize(50, 50)\nprint('PAKET', len(colorcet.fire))"})
        assert "PAKET 256" in str(r.get("log")), r

        step("Update per Klick")
        page.evaluate("() => { setCode(\"size(70, 70)\\nbackground('#da70d6')  # noch nicht gespeichert\"); persist(); }")
        marker = APP / "python/Lib/this.py"                                        # der Installer muss die Datei wiederherstellen
        marker.unlink()
        page.wait_for_selector("#appUpdate", timeout=20000)
        page.click("#appUpdate")
        page.click("dialog[open] .primary")
        until("altes plotart beendet", lambda: not any(x.lower().endswith("plotart.exe") for x in processes()), 90)
        time.sleep(3)
        shot("5-update")
        page = until("neues plotart gestartet", studio, 240)
        assert marker.is_file(), "Dateien nicht erneuert"
        assert "noch nicht gespeichert" in page.evaluate("() => getCode()"), "offene Skizze verloren"
        r = call(page, "sketch_run", {"source": "import colorcet\nsize(50, 50)\nprint('PAKET NOCH DA')"})
        assert "PAKET NOCH DA" in str(r.get("log")), r
        time.sleep(2)
        shot("6-nach-update")

        step("Schließen")
        subprocess.run(["taskkill", "/IM", "plotart.exe"], check=True)             # wie das X am Fenster
        until("alles beendet", lambda: not processes(), 30)

    step("Deinstallieren")
    subprocess.run([APP / "unins000.exe", "/VERYSILENT", "/SUPPRESSMSGBOXES", "/NORESTART"], check=True, timeout=120)
    until("Programmordner weg", lambda: not (APP / "plotart.exe").exists() and not (APP / "python").exists(), 60)
    assert (sketches / "Prüfung äöü.py").is_file(), "Skizzen dürfen nie gelöscht werden"
    assert not any(p.exists() for p in links)
    print("\n✓ Alles bestanden")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
