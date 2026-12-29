extends Node3D
## Beispiel: links das Bild der Skizze auf einer Wand, davor ihre 3D-Körper, rechts die Regler.

@onready var plotart: Plotart = $Plotart
var _body := MeshInstance3D.new()
var _wall := MeshInstance3D.new()
var _box := VBoxContainer.new()
var _note := Label.new()
var _sliders := {}


func _ready() -> void:
	var camera := Camera3D.new()
	add_child(camera)
	camera.position = Vector3(0.5, 0.35, 2.6)
	camera.look_at(Vector3(-0.2, 0, 0))
	var sun := DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(-50, -35, 0)
	add_child(sun)
	var world := WorldEnvironment.new()
	world.environment = Environment.new()
	world.environment.background_mode = Environment.BG_COLOR
	world.environment.background_color = Color(0.1, 0.1, 0.11)
	world.environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	world.environment.ambient_light_color = Color.WHITE
	world.environment.ambient_light_energy = 0.4
	add_child(world)

	var quad := QuadMesh.new()
	var paint := StandardMaterial3D.new()
	paint.albedo_texture = plotart.texture
	paint.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	quad.material = paint
	quad.size = Vector2(2, 2)
	_wall.mesh = quad
	_wall.position = Vector3(-0.3, 0, -1.2)
	add_child(_wall)
	_body.mesh = plotart.mesh
	add_child(_body)

	var ui := CanvasLayer.new()
	add_child(ui)
	_box.position = Vector2(20, 20)
	_box.custom_minimum_size = Vector2(260, 0)
	ui.add_child(_box)
	_note.text = "Verbinde mit plotart …"
	_box.add_child(_note)

	plotart.sketch_changed.connect(_on_sketch)
	plotart.slider_changed.connect(func(slider, value): if _sliders.has(slider): _sliders[slider].set_value_no_signal(value))
	plotart.disconnected.connect(func(): _note.text = "Verbindung getrennt. Läuft plotart?")
	plotart.failed.connect(func(message): _note.text = message)


func _process(delta: float) -> void:
	_body.rotate_y(delta * 0.4)


func _on_sketch(sketch: Dictionary) -> void:
	_note.text = sketch.get("title", "plotart")
	var w: float = sketch.get("width") if sketch.get("width") else 1.0
	var h: float = sketch.get("height") if sketch.get("height") else 1.0
	(_wall.mesh as QuadMesh).size = Vector2(w, h) * 2.0 / maxf(w, h)
	for child in _box.get_children():
		if child != _note:
			child.queue_free()
	_sliders.clear()
	for p in sketch.get("params", []):
		if p["choices"] or p["min"] == null or p["max"] == null or not (p["value"] is float):
			continue
		var label := Label.new()
		label.text = p["label"]
		_box.add_child(label)
		var slider := HSlider.new()
		slider.custom_minimum_size = Vector2(260, 0)
		slider.min_value = p["min"]
		slider.max_value = p["max"]
		slider.step = p["step"] if p["step"] else (p["max"] - p["min"]) / 200.0
		slider.value = p["value"]
		var slider_name: String = p["name"]
		slider.value_changed.connect(func(v): plotart.set_slider(slider_name, v))
		_box.add_child(slider)
		_sliders[slider_name] = slider
