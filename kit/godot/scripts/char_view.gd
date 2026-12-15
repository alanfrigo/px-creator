## Draws one actor from the sheets the kit built: body (<char>_<anim>.png, rows = the dirs in <char>.json, 16x16 cells,
## feet on row 14) and the weapon as a SEPARATE sprite (weapons/<sprite>.png, 8 orientations, 32x32, grip at 16,16)
## placed by the per-frame hand data, behind or in front of the body.
## It only reads the rules' state. Its own clocks stop while the actor is in hit-stop, so the impact frame HOLDS.
extends Node2D

const KD = preload("res://scripts/kit_data.gd")

const ORIGIN := Vector2(-8, -14)          # top-left of a 16x16 cell relative to the feet
const WADE_ROW := 12                      # rows 12..15 of the cell (the feet) are under water when wading
const TELEGRAPH_FROM := 0.45             # the red blink starts at 45% of the wind-up
const REMAINS_FRAME := {"skeleton": 0, "goblin": 1, "knight": 2}

var actor                                 # sim.gd Actor
var meta: Dictionary
var weapons: Dictionary
var mat: ShaderMaterial
var clock_ms := 0.0
var hit_age := 99.0
var hit_dir := Vector2.ZERO
var hit_power := 0.0
var stepped := false                      # true on the frame a foot lands (for step dust)
var wading := false                       # set by the scene: in shallow water the feet are hidden under a foam line
var _last := ""


func setup(a, weapon_defs: Dictionary, shader: Shader) -> void:
	actor = a
	weapons = weapon_defs
	meta = _load_meta(a.char_id)
	mat = ShaderMaterial.new()
	mat.shader = shader
	material = mat
	position = a.pos.round()


static func _load_meta(char_id: String) -> Dictionary:
	var f := FileAccess.open("res://assets/char/%s.json" % char_id, FileAccess.READ)
	return JSON.parse_string(f.get_as_text())


func on_hit(dir: Vector2, power: float) -> void:
	hit_age = 0.0
	hit_dir = dir
	hit_power = power


func advance(dt: float) -> void:
	if actor.freeze <= 0.0:
		clock_ms += dt * 1000.0
		hit_age += dt
	position = actor.pos.round()
	z_index = -4 if actor.state == "dead" and actor.kind != "hero" else 0
	# flash in steps (0 / 0.55 / 1), the telegraph blink reuses the same shader in the warning colour
	var amount := _flash_amount(hit_age, hit_power)
	var col := KD.color("glint")
	if amount == 0.0 and actor.kind != "hero" and actor.state == "attack":
		var w: float = actor.atk["windup"]
		if actor.t < w and actor.t >= w * TELEGRAPH_FROM and int(actor.t * 16.0) % 2 == 0:
			amount = 0.55
			col = KD.color("blood1")
	if actor.kind == "hero" and actor.invuln > 0.0 and amount == 0.0 and int(actor.invuln * 20.0) % 2 == 0:
		amount = 0.55
	mat.set_shader_parameter("amount", amount)
	mat.set_shader_parameter("flash_color", col)
	var cur := _current()
	var key := "%s:%d" % [cur[0], cur[1]]
	stepped = cur[0] == "walk" and key != _last and (cur[1] == 0 or cur[1] == 2)
	_last = key
	queue_redraw()


## [anim, frame] for the current state.
func _current() -> Array:
	var anims: Dictionary = meta["anims"]
	match actor.state:
		"attack":
			var anim := "strike" if actor.kind != "hero" else String(weapons[actor.weapon_id]["anim"])
			return [anim, attack_frame(anims[anim]["phases"], actor.atk["windup"], actor.atk["active"], actor.atk["recovery"], actor.t)]
		"walk":
			return ["walk", cycle_frame(anims["walk"]["dur"], clock_ms)]
		"hurt":
			return ["hurt", once_frame(anims["hurt"]["dur"], actor.t * 1000.0)]
		"dead":
			if anims.has("die"):
				var total := 0.0
				for d in anims["die"]["dur"]:
					total += d
				if actor.dead_t * 1000.0 > total + 250.0 and REMAINS_FRAME.has(actor.char_id):
					return ["remains", REMAINS_FRAME[actor.char_id]]
				return ["die", once_frame(anims["die"]["dur"], actor.dead_t * 1000.0)]
			return ["hurt", 1]
	return ["idle", cycle_frame(anims["idle"]["dur"], clock_ms)]


func _draw() -> void:
	var cur := _current()
	var anim: String = cur[0]
	var fi: int = cur[1]
	var o := ORIGIN + _recoil()
	if anim == "remains":
		draw_texture_rect_region(KD.tex("props/remains.png"), Rect2(ORIGIN, Vector2(16, 16)), Rect2(fi * 16, 0, 16, 16))
		return
	var dname := KD.dir4(actor.facing)
	var row: int = meta["dirs"].find(dname)
	var a: Dictionary = meta["anims"][anim]
	var wi = null
	if a.get("weapon") != null and a["weapon"].has(dname):
		wi = a["weapon"][dname][fi]
	var wtex: Texture2D = null
	if wi != null:
		wtex = KD.tex("weapons/%s.png" % weapons[actor.weapon_id]["sprite"])
	if wtex and not wi["front"]:
		_draw_weapon(wtex, wi, o)
	var body := KD.tex("char/%s_%s.png" % [actor.char_id, anim])
	if wading and actor.state != "dead":
		# the bottom 3 rows (feet) are simply not drawn, then 1 px of foam that crawls: no alpha, no tint
		draw_texture_rect_region(body, Rect2(o, Vector2(16, WADE_ROW)), Rect2(fi * 16, row * 16, 16, WADE_ROW))
		var f := int(clock_ms / 160.0)
		for x in range(4, 12):
			if (x + f) % 3 != 0:
				draw_rect(Rect2(o.x + x, o.y + WADE_ROW, 1, 1), KD.color("water1" if (x + f) % 3 == 1 else "water2"))
	else:
		draw_texture_rect_region(body, Rect2(o, Vector2(16, 16)), Rect2(fi * 16, row * 16, 16, 16))
	if wtex and wi["front"]:
		_draw_weapon(wtex, wi, o)


func _draw_weapon(tex: Texture2D, wi: Dictionary, o: Vector2) -> void:
	var at := o + Vector2(float(wi["x"]) - 16.0, float(wi["y"]) - 16.0)
	draw_texture_rect_region(tex, Rect2(at, Vector2(32, 32)), Rect2(int(wi["orient"]) * 32, 0, 32, 32))


# ------------------------------------------------------------------ game feel (port of pxkit/feel.py)
## Knock-back in steps (100% -> 50% -> 0) over 0.09+0.07*power s, plus a 1 px body shake at 60 Hz. Whole pixels.
func _recoil() -> Vector2:
	var out := Vector2.ZERO
	var dur := 0.09 + 0.07 * hit_power
	if hit_age < dur and hit_dir != Vector2.ZERO:
		var dist := clampf(round(1.0 + 3.0 * hit_power), 1.0, 4.0)
		var k := 1.0 if hit_age < dur * 0.4 else 0.5
		var d := hit_dir.normalized() * dist * k
		out = Vector2(roundf(d.x), roundf(d.y))
	if hit_age < 0.04 + 0.1 * hit_power:
		out.x += 1.0 if int(hit_age * 60.0) % 2 == 0 else -1.0
	return out


static func _flash_amount(age: float, power: float) -> float:
	var dur := 0.05 + 0.07 * power
	if age >= dur:
		return 0.0
	return 1.0 if age < dur * 0.5 else 0.55


# ------------------------------------------------------------------ frame pickers (port of pxkit/runtime.py)
static func phase_frame(phase: Array, progress: float) -> int:
	var total := 0.0
	for f in phase:
		total += f["weight"]
	var t := clampf(progress, 0.0, 0.999999) * total
	var acc := 0.0
	for f in phase:
		acc += f["weight"]
		if t < acc:
			return int(f["frame"])
	return int(phase[-1]["frame"])


## The DURATIONS come from the weapon (or enemy) data; the animation only says how the time is split.
static func attack_frame(ph: Dictionary, windup: float, active: float, recovery: float, t: float) -> int:
	if t < windup:
		return phase_frame(ph["windup"], t / windup)
	t -= windup
	if t < active:
		return phase_frame(ph["active"], t / active)
	t -= active
	return phase_frame(ph["recover"], minf(1.0, t / recovery))


static func cycle_frame(durs: Array, t_ms: float) -> int:
	var total := 0.0
	for d in durs:
		total += d
	var t := fmod(t_ms, total)
	for i in durs.size():
		if t < durs[i]:
			return i
		t -= durs[i]
	return durs.size() - 1


static func once_frame(durs: Array, t_ms: float) -> int:
	var t := t_ms
	for i in durs.size():
		if t < durs[i]:
			return i
		t -= durs[i]
	return durs.size() - 1
