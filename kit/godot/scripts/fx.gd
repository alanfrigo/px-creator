## Event -> recipe -> layers (port of pxkit/fx.py). The game rules emit events with a few facts (position, direction,
## power 0..1, material, tag); this only READS them. It never decides damage or timing, so any feedback can be scaled
## or switched off without changing the game. A recipe is data/vfx.json -> "effects"[key], a list of layers:
##   p = particles, s = sprite sheet, l = light, k = camera shake, f = full-screen flash, snd = sound.
## Keys compose (impact.weapon.<id> + impact.material.<m> + impact.tag.<t>); a missing key is silently skipped.
extends Node

const KD = preload("res://scripts/kit_data.gd")
const Layer = preload("res://scripts/fx_layer.gd")

const MAX_SHAKE_PX := 7
const MAX_IMPULSES := 6
const PRESETS := {   # presentation multipliers only (same as pxkit/feel.py)
	"subtle": {"particles": 0.55, "shake": 0.33, "light": 0.7, "flash": 0.5},
	"balanced": {"particles": 1.0, "shake": 0.65, "light": 1.0, "flash": 1.0},
	"cinematic": {"particles": 1.5, "shake": 1.0, "light": 1.3, "flash": 1.4},
}

var effects: Dictionary
var presets: Dictionary
var cells: Dictionary = {}       # vfx sheet name -> Vector2i cell size (from art_manifest.json)
var rules: Dictionary = PRESETS["balanced"]
## Additive lights only read in DARK scenes (cave, night). In daylight they wash the frame and add colours that are
## not in the palette, so a daylight scene turns them off; the "l" layers stay in the data for the dark scenes.
var lights_enabled := true
var layers: Dictionary = {}      # ground | world | top -> Layer
var light_parent: Node2D
var flash_rect: ColorRect
var sounds: Array = []           # sound layers are recorded here; playing them is the audio milestone
var _queue: Array = []
var _impulses: Array = []
var _lights: Array = []
var _flash_until := 0.0
var _light_tex: Texture2D
var _rng := RandomNumberGenerator.new()


func setup(ground: Layer, world: Layer, top: Layer, lights_under: Node2D, flash: ColorRect, preset := "balanced") -> void:
	var vfx: Dictionary = KD.json("data/vfx.json")
	effects = vfx["effects"]
	presets = vfx["particles"]
	var man: Dictionary = KD.json("art_manifest.json")["sheets"]
	for path in man:
		if man[path]["kind"] == "vfx":
			cells[man[path]["name"]] = Vector2i(man[path]["cell"][0], man[path]["cell"][1])
	layers = {"ground": ground, "world": world, "top": top}
	var seed := 1
	for k in layers:
		layers[k].rng.seed = seed
		seed += 1
	light_parent = lights_under
	flash_rect = flash
	rules = PRESETS[preset]
	_light_tex = _make_light_texture()


## ctx: {pos: Vector2, dir: Vector2, power: float, now: float}
func play(keys: Array, ctx: Dictionary) -> void:
	for key in keys:
		for layer in effects.get(key, []):
			var delay: float = layer.get("delay", 0.0)
			if delay > 0.0:
				_queue.append([ctx["now"] + delay, layer, ctx])
			else:
				_run(layer, ctx)


func _run(L: Dictionary, c: Dictionary) -> void:
	var off: Array = L.get("off", [0, 0])
	var pos: Vector2 = c["pos"] + Vector2(off[0], off[1])
	var hit: Vector2 = c["dir"]
	var power: float = c["power"]
	var now: float = c["now"]
	if L.has("p"):
		var d := Vector2.ZERO
		match String(L.get("dir", "hit")):
			"hit", "face":
				d = hit
			"back":
				d = -hit
		layers[L.get("layer", "world")].emit(presets[L["p"]], pos.x, pos.y, d, power, float(L.get("n", 1.0)) * rules["particles"])
	if L.has("s"):
		var name: String = L["s"]
		var cell: Vector2i = cells[name]
		var tex := KD.tex("vfx/%s.png" % name)
		var row := KD.orient8(hit) if L.get("orient", false) and tex.get_height() > cell.y else 0
		layers[L.get("layer", "top")].add_sprite(tex, cell.x, cell.y, row, pos.x, pos.y, float(L.get("fps", 30)),
			L.get("loop", false), L.get("hold", false))
	if L.has("k"):
		_add_shake(float(L["k"]) * rules["shake"], float(L.get("dur", 0.12)), hit if L.get("dir", false) else Vector2.ZERO, now)
	if L.has("l") and lights_enabled:
		_add_light(Color(String(L["l"])), float(L.get("e", 1.0)) * rules["light"], float(L.get("r", 30)), float(L.get("dur", 0.1)), pos, now)
	if L.has("f"):
		var a := minf(0.3, round(float(L.get("a", 0.1)) * rules["flash"] / 0.04) * 0.04)   # <= 0.3, steps of 0.04
		if a > 0.0:
			var col := Color(String(L["f"]))
			col.a = a
			flash_rect.color = col
			flash_rect.visible = true
			_flash_until = now + float(L.get("dur", 0.06))
	if L.has("snd"):
		var pitch: Array = L.get("pitch", [1, 1])
		sounds.append([now, L["snd"], L.get("vol", 1.0), _rng.randf_range(pitch[0], pitch[1])])
		if sounds.size() > 64:
			sounds.pop_front()


func update(dt: float, now: float) -> void:
	var due: Array = []
	var later: Array = []
	for q in _queue:
		(due if q[0] <= now else later).append(q)
	_queue = later
	for q in due:
		_run(q[1], q[2])
	for k in layers:
		layers[k].step(dt)
	if flash_rect.visible and now >= _flash_until:
		flash_rect.visible = false
	var keep: Array = []
	for l in _lights:
		var light: PointLight2D = l[0]
		if now >= l[1]:
			light.queue_free()
		else:
			keep.append(l)
	_lights = keep


# ------------------------------------------------------------------ camera shake (port of feel.Shake)
func _add_shake(amp: float, dur: float, dir: Vector2, now: float) -> void:
	if amp <= 0.0:
		return
	if _impulses.size() >= MAX_IMPULSES:
		_impulses.pop_front()
	_impulses.append({"amp": amp, "dur": dur, "dir": dir, "t0": now})


## Sum of impulses, amplitude a*k^2 (quadratic decay), sign flipping at 40 Hz, ALWAYS whole pixels.
func shake_offset(now: float) -> Vector2i:
	var o := Vector2.ZERO
	var alive: Array = []
	for im in _impulses:
		var age: float = now - im["t0"]
		if age >= im["dur"]:
			continue
		alive.append(im)
		var k: float = 1.0 - age / im["dur"]
		var a: float = im["amp"] * k * k
		var sgn := 1.0 if int(age * 80.0) % 2 == 0 else -1.0
		var d: Vector2 = im["dir"]
		if d != Vector2.ZERO:
			o += sgn * a * d.normalized()
		else:
			o += Vector2(sgn * a * 0.7, -sgn * a * 0.7)
	_impulses = alive
	return Vector2i(clampi(roundi(o.x), -MAX_SHAKE_PX, MAX_SHAKE_PX), clampi(roundi(o.y), -MAX_SHAKE_PX, MAX_SHAKE_PX))


# ------------------------------------------------------------------ lights
func _add_light(col: Color, energy: float, radius: float, dur: float, pos: Vector2, now: float) -> void:
	if _lights.size() >= 8:
		return
	var light := PointLight2D.new()
	light.texture = _light_tex
	light.texture_scale = radius / 128.0          # half the radius: at native resolution a big light washes the scene
	light.color = col
	light.energy = energy * 0.3
	light.position = pos.round()
	light_parent.add_child(light)
	_lights.append([light, now + dur])


## A light in 3 hard steps (no smooth gradient), so lit ground changes in bands, like the art.
static func _make_light_texture() -> Texture2D:
	var img := Image.create(128, 128, false, Image.FORMAT_RGBA8)
	for y in 128:
		for x in 128:
			var d := Vector2(x - 63.5, y - 63.5).length() / 64.0
			var v := 1.0 if d < 0.35 else (0.55 if d < 0.7 else (0.25 if d < 1.0 else 0.0))
			img.set_pixel(x, y, Color(v, v, v, v))
	return ImageTexture.create_from_image(img)
