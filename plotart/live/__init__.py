"""Live connection to other programs (cables, TouchDesigner, your own web page) over WebSocket.

hub.py        clients, state, and the player that keeps a sketch running without the Studio
stream.py     one frame → picture, lines, 3D bodies (runs in the sketch process)
websocket.py  WebSocket protocol (RFC 6455) in pure Python

The messages are described in docs/live-verbindung.md.
"""
