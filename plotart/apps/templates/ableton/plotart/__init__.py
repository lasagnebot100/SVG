"""plotart für Ableton Live: ein Control-Surface-Skript, ohne Max for Live.

Live lädt es aus User Library/Remote Scripts/plotart. Danach in den Einstellungen unter
„Link, Tempo & MIDI“ als Bedienoberfläche „plotart“ wählen (Eingang und Ausgang bleiben leer).
"""


def create_instance(c_instance):
    from .surface import Plotart
    return Plotart(c_instance)
