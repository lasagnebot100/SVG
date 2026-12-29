class_name Plotart
extends Node
## Verbindung zu plotart: Bild, 3D-Körper und Regler der offenen Skizze, live.
##
## Diese eine Datei genügt für ein eigenes Projekt: hineinkopieren, einen Node „Plotart“ anlegen.
##   $Plotart.texture                     das laufende Bild, passt in jedes Material und TextureRect
##   $Plotart.mesh                        die 3D-Körper der Skizze mit Farben je Ecke
##   $Plotart.set_slider("Ringe", 12)     einen Regler bewegen
##   $Plotart.send_value("/spieler/x", x) in der Skizze: osc("/spieler/x")

signal connected
signal disconnected
signal sketch_changed(sketch: Dictionary)          ## Titel, Größe und Regler ("params")
signal slider_changed(slider: String, value: Variant)
signal picture_changed
signal mesh_changed
signal value_received(address: String, values: Array)   ## osc_send() aus der Skizze
signal file_received(what: String, data: PackedByteArray)  ## Antwort auf request_file()
signal failed(message: String)

@export var url := "ws://127.0.0.1:__PORT__"
@export var want_picture := true
@export var want_mesh := false
@export var picture_width := 1024
@export var fps := 30.0
@export var token := ""                             ## nur nötig, wenn plotart im Netzwerk läuft

var texture := ImageTexture.new()
var mesh := ArrayMesh.new()
var sketch := {}

var _ws: WebSocketPeer
var _open := false
var _wait := 0.0


func _process(delta: float) -> void:
	if _ws == null:
		_wait -= delta
		if _wait <= 0.0:
			_ws = WebSocketPeer.new()
			_ws.inbound_buffer_size = 32 * 1024 * 1024   # ein großes Netz passt nicht in die üblichen 64 KB
			_ws.outbound_buffer_size = 16 * 1024 * 1024
			if _ws.connect_to_url(url) != OK:
				_drop()
		return
	_ws.poll()
	var state := _ws.get_ready_state()
	if state == WebSocketPeer.STATE_OPEN:
		if not _open:
			_open = true
			_order()
			connected.emit()
		var picture := PackedByteArray()
		while _ws.get_available_packet_count() > 0:
			var packet := _ws.get_packet()
			if _ws.was_string_packet():
				_message(packet.get_string_from_utf8())
			else:
				picture = packet                         # nur das neueste Bild zählt
		if not picture.is_empty():
			_picture(picture)
	elif state == WebSocketPeer.STATE_CLOSED:
		_drop()


func _drop() -> void:
	_ws = null
	_wait = 2.0
	if _open:
		_open = false
		disconnected.emit()


func _order() -> void:
	var want := ["osc"]
	if want_picture:
		want.append("image")
	if want_mesh:
		want.append("mesh")
	_send({"type": "hello", "name": "godot", "want": want, "format": "png", "width": picture_width,
		"fps": fps, "token": token})


func _send(message: Dictionary) -> void:
	if _open:
		_ws.send_text(JSON.stringify(message))


func set_slider(slider: String, value: Variant) -> void:
	_send({"type": "param", "name": slider, "value": value})


func send_value(address: String, value: Variant) -> void:
	_send({"type": "values", "values": {address: value}})


func random_seed() -> void:
	_send({"type": "random"})


## Bild an die Skizze schicken, dort: live_image("godot")
func send_picture(image: Image) -> void:
	if _open:
		_ws.send(image.save_png_to_buffer(), WebSocketPeer.WRITE_MODE_BINARY)


## "png", "svg" oder "glb" in voller Qualität, die Antwort kommt mit file_received
func request_file(what: String, width := 4096) -> void:
	_send({"type": "get", "what": what, "width": width})


func _picture(data: PackedByteArray) -> void:
	var image := Image.new()
	if image.load_png_from_buffer(data) != OK:
		return
	if texture.get_image() != null and texture.get_size() == Vector2(image.get_size()):
		texture.update(image)
	else:
		texture.set_image(image)
	picture_changed.emit()


func _message(text: String) -> void:
	var m: Variant = JSON.parse_string(text)
	if not m is Dictionary:
		return
	match m.get("type"):
		"sketch":
			sketch = m
			sketch_changed.emit(m)
		"param":
			for p in sketch.get("params", []):
				if p["name"] == m["name"]:
					p["value"] = m["value"]
			slider_changed.emit(m["name"], m["value"])
		"mesh":
			_build(m)
			mesh_changed.emit()
		"osc":
			value_received.emit(m["address"], m["values"])
		"file":
			if m.has("error"):
				failed.emit(m["error"])
			elif m["what"] == "svg":
				file_received.emit("svg", String(m["data"]).to_utf8_buffer())
			else:
				file_received.emit(m["what"], Marshalls.base64_to_raw(m["data"]))
		"error":
			if m.get("message", "") != "":
				failed.emit(m["message"])


func _build(m: Dictionary) -> void:
	mesh.clear_surfaces()
	var v := PackedFloat32Array(m["vertices"])
	if v.is_empty():
		return
	var n := PackedFloat32Array(m["normals"])
	var c := PackedFloat32Array(m["colors"])
	var count := v.size() / 3
	var points := PackedVector3Array()
	var normals := PackedVector3Array()
	var colors := PackedColorArray()
	points.resize(count)
	normals.resize(count)
	colors.resize(count)
	for i in count:
		points[i] = Vector3(v[i * 3], v[i * 3 + 1], v[i * 3 + 2])
		normals[i] = Vector3(n[i * 3], n[i * 3 + 1], n[i * 3 + 2])
		colors[i] = Color(c[i * 4], c[i * 4 + 1], c[i * 4 + 2], c[i * 4 + 3])
	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = points
	arrays[Mesh.ARRAY_NORMAL] = normals
	arrays[Mesh.ARRAY_COLOR] = colors
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	var material := StandardMaterial3D.new()
	material.vertex_color_use_as_albedo = true
	material.vertex_color_is_srgb = true
	material.cull_mode = BaseMaterial3D.CULL_DISABLED       # Flächen von plotart haben zwei Seiten
	mesh.surface_set_material(0, material)
