"""Live ↔ plotart über OSC.

Live → plotart (UDP, Port __OSC_IN__)
    /ableton/tempo bpm · /ableton/laeuft 0|1 · /ableton/schlag n (bei jedem Schlag) · /ableton/zeit Schläge
    /ableton/pegel 0…1 (Master) · /ableton/spur/<n>/pegel 0…1 · /ableton/spur/<n>/name
    /ableton/makro/<n> 0…1 (die ersten acht Regler des ausgewählten Geräts)
    /regler/<Name> 0…1 für jeden Regler in Live, der „plotart <Name>“ heißt, zum Beispiel ein umbenanntes Makro

plotart → Live (UDP, Port __OSC_OUT__, in der Skizze mit osc_send)
    /ableton/tempo bpm · /ableton/start · /ableton/stop · /ableton/szene n
    /ableton/clip spur platz · /ableton/spur/<n>/lautstaerke 0…1 · /ableton/spur/<n>/stumm 0|1
    /ableton/makro/<n> 0…1

Live ruft update_display() etwa zehnmal je Sekunde auf, feiner geht es ohne Max for Live nicht. Alles läuft im
Hauptthread von Live und wartet nie, sonst würde die Oberfläche stocken.
"""
import socket
import struct
import time
from urllib.parse import quote

SEND_TO = ("127.0.0.1", __OSC_IN__)
LISTEN = ("127.0.0.1", __OSC_OUT__)
TRACKS = 16
PREFIX = "plotart "


# ------------------------------------------------------------------ OSC, nur was hier gebraucht wird
def _text(s):
    b = s.encode("utf-8")
    return b + b"\0" * (4 - len(b) % 4)


def encode(address, *args):
    tags, data = ",", b""
    for a in args:
        if isinstance(a, str):
            tags, data = tags + "s", data + _text(a)
        elif isinstance(a, (bool, int)):
            tags, data = tags + "i", data + struct.pack(">i", int(a))
        else:
            tags, data = tags + "f", data + struct.pack(">f", float(a))
    return _text(address) + _text(tags) + data


def decode(data):
    """→ (Adresse, Werte) einer einzelnen Nachricht."""
    def text(i):
        end = data.index(b"\0", i)
        return data[i:end].decode("utf-8", "replace"), (end // 4 + 1) * 4
    address, i = text(0)
    values = []
    if i < len(data):
        tags, i = text(i)
        for t in tags[1:]:
            if t in "if":
                values.append(struct.unpack_from(">" + t, data, i)[0])
                i += 4
            elif t == "s":
                s, i = text(i)
                values.append(s)
            elif t in "TF":
                values.append(t == "T")
            else:
                break
    return address, values


# ------------------------------------------------------------------ Live
class Plotart:
    def __init__(self, c_instance):
        self._c = c_instance
        self._last = {}
        self._named, self._next_scan = [], 0.0
        self._beat = None
        self._out = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self._out.setblocking(False)
        self._in = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self._in.setblocking(False)
        try:
            self._in.bind(LISTEN)
            c_instance.show_message("plotart: verbunden")
        except OSError:
            self._in.close()
            self._in = None
            c_instance.show_message("plotart: Port %d ist belegt, Live kann nichts empfangen" % LISTEN[1])

    # -------------------------------------------------------------- was Live aufruft
    def update_display(self):
        self._receive()
        try:
            self._report()
        except (RuntimeError, AttributeError):      # etwas wurde gerade gelöscht: beim nächsten Mal wieder
            self._next_scan = 0.0

    def disconnect(self):
        self._out.close()
        if self._in is not None:
            self._in.close()

    def connect_script_instances(self, scripts):
        pass

    def can_lock_to_devices(self):
        return False

    def suggest_input_port(self):
        return ""

    def suggest_output_port(self):
        return ""

    def suggest_map_mode(self, cc_no, channel):
        return 0

    def refresh_state(self):
        self._last.clear()

    def build_midi_map(self, midi_map_handle):
        pass

    def receive_midi(self, midi_bytes):
        pass

    # -------------------------------------------------------------- Live → plotart
    def _send(self, address, *values):
        try:
            self._out.sendto(encode(address, *values), SEND_TO)
        except OSError:
            pass

    def _changed(self, address, value):
        if isinstance(value, float):
            value = round(value, 4)
        if self._last.get(address) != value:
            self._last[address] = value
            self._send(address, value)

    def _report(self):
        song = self._c.song()
        self._changed("/ableton/tempo", float(song.tempo))
        self._changed("/ableton/laeuft", int(song.is_playing))
        now = float(song.current_song_time)
        self._changed("/ableton/zeit", now)
        if song.is_playing and int(now) != self._beat:
            self._beat = int(now)
            self._send("/ableton/schlag", self._beat)
        self._changed("/ableton/pegel", self._level(song.master_track))
        for i, track in enumerate(list(song.tracks)[:TRACKS], 1):
            self._changed("/ableton/spur/%d/pegel" % i, self._level(track))
            self._changed("/ableton/spur/%d/name" % i, str(track.name))
        device = self._device()
        if device is not None:
            for i, p in enumerate(list(device.parameters)[1:9], 1):      # 0 ist der Ein/Aus-Schalter
                self._changed("/ableton/makro/%d" % i, self._part(p))
        if time.time() > self._next_scan:                                # neue Namen suchen kostet, also selten
            self._next_scan = time.time() + 2.0
            self._named = self._scan(song)
        for p in self._named:
            name = str(p.name)
            if name.lower().startswith(PREFIX):
                self._changed("/regler/" + quote(name[len(PREFIX):].strip()), self._part(p))

    @staticmethod
    def _level(track):
        if getattr(track, "has_audio_output", True):
            return float(max(track.output_meter_left, track.output_meter_right))
        return 0.0

    @staticmethod
    def _part(p):
        return (float(p.value) - p.min) / (p.max - p.min) if p.max > p.min else 0.0

    def _device(self):
        return self._c.song().view.selected_track.view.selected_device

    @staticmethod
    def _scan(song):
        found = []

        def look(devices):
            for d in devices:
                found.extend(p for p in d.parameters if str(p.name).lower().startswith(PREFIX))
                if getattr(d, "can_have_chains", False):
                    for chain in d.chains:
                        look(chain.devices)
        for track in list(song.tracks) + list(song.return_tracks) + [song.master_track]:
            look(track.devices)
        return found

    # -------------------------------------------------------------- plotart → Live
    def _receive(self):
        if self._in is None:
            return
        latest = {}
        for _ in range(500):                         # nie endlos, auch wenn jemand sehr viel schickt
            try:
                data = self._in.recv(4096)
            except OSError:
                break
            try:
                address, values = decode(data)
            except (ValueError, struct.error, IndexError):
                continue
            # Regler: nur der letzte Stand zählt. Clips und Szenen: jeder Start zählt.
            latest[(address, tuple(values) if address.endswith(("/clip", "/szene")) else None)] = values
        for (address, _), values in latest.items():
            try:
                self._do(address, values)
            except (RuntimeError, AttributeError, IndexError, ValueError, TypeError):
                pass                                 # falsche Nummer oder etwas, das es gerade nicht gibt

    def _do(self, address, values):
        song = self._c.song()
        parts = address.strip("/").split("/")
        if parts[0] != "ableton" or len(parts) < 2:
            return
        what, v = parts[1], values[0] if values else None
        if what == "tempo":
            song.tempo = max(20.0, min(999.0, float(v)))
        elif what == "start":
            song.start_playing()
        elif what == "stop":
            song.stop_playing()
        elif what == "szene":
            song.scenes[_index(v)].fire()
        elif what == "clip":
            song.tracks[_index(v)].clip_slots[_index(values[1])].fire()
        elif what == "makro" and len(parts) == 3:
            self._set(list(self._device().parameters)[_index(parts[2]) + 1], v)
        elif what == "spur" and len(parts) == 4:
            track = song.tracks[_index(parts[2])]
            if parts[3] == "lautstaerke":
                self._set(track.mixer_device.volume, v)
            elif parts[3] == "stumm":
                track.mute = bool(v)

    @staticmethod
    def _set(p, part):
        if p.is_enabled:
            p.value = p.min + max(0.0, min(1.0, float(part))) * (p.max - p.min)


def _index(v):
    n = int(v)
    if n < 1:
        raise IndexError(n)
    return n - 1
