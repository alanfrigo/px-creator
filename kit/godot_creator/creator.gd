## 24 px modular character creator. Everything is drawn at 240x135 and scaled by a whole number.
## The art, the choices, the draw order and the timing come from data/creator.json (written by examples/creator24.py).
##   Keys: up/down row, left/right change, Q/E turn, Space walk, R random, Enter save, F11 full screen.
##   Record: godot --path godot --fixed-fps 50 -- --demo --shots=<dir>
##   Compare with the Python compose: godot --headless --path godot -- --verify=<dir with configs.json>
extends Node2D

const FONT := {
	"A": "01110 10001 10001 11111 10001 10001 10001", "B": "11110 10001 10001 11110 10001 10001 11110",
	"C": "01110 10001 10000 10000 10000 10001 01110", "D": "11110 10001 10001 10001 10001 10001 11110",
	"E": "11111 10000 10000 11110 10000 10000 11111", "F": "11111 10000 10000 11110 10000 10000 10000",
	"G": "01110 10001 10000 10111 10001 10001 01110", "H": "10001 10001 10001 11111 10001 10001 10001",
	"I": "11111 00100 00100 00100 00100 00100 11111", "J": "00111 00010 00010 00010 00010 10010 01100",
	"K": "10001 10010 10100 11000 10100 10010 10001", "L": "10000 10000 10000 10000 10000 10000 11111",
	"M": "10001 11011 10101 10101 10001 10001 10001", "N": "10001 11001 10101 10011 10001 10001 10001",
	"O": "01110 10001 10001 10001 10001 10001 01110", "P": "11110 10001 10001 11110 10000 10000 10000",
	"Q": "01110 10001 10001 10001 10101 10010 01101", "R": "11110 10001 10001 11110 10100 10010 10001",
	"S": "01111 10000 10000 01110 00001 00001 11110", "T": "11111 00100 00100 00100 00100 00100 00100",
	"U": "10001 10001 10001 10001 10001 10001 01110", "V": "10001 10001 10001 10001 10001 01010 00100",
	"W": "10001 10001 10001 10101 10101 11011 10001", "X": "10001 10001 01010 00100 01010 10001 10001",
	"Y": "10001 10001 01010 00100 00100 00100 00100", "Z": "11111 00001 00010 00100 01000 10000 11111",
	"<": "00010 00100 01000 10000 01000 00100 00010", ">": "01000 00100 00010 00001 00010 00100 01000",
	"!": "00100 00100 00100 00100 00100 00000 00100", " ": "00000 00000 00000 00000 00000 00000 00000",
}
## accented capitals: base letter + two rows above it (or a cedilla below)
const ACCENT := {"Á": ["A", "00010 00100", false], "É": ["E", "00010 00100", false], "Ó": ["O", "00010 00100", false],
	"Ã": ["A", "01001 10110", false], "Ç": ["C", "00100 01000", true]}
const ROWS := [["SEXO", "sex"], ["CABELO", "hair"], ["DETALHE", "detail"], ["TRONCO", "torso"], ["PERNAS", "legs"],
	["PELE", "skin"], ["COR CABELO", "hairc"], ["COR TRONCO", "topc"], ["COR PERNAS", "bottomc"]]
const COLOUR_ROWS := {"skin": "skin", "hairc": "hair", "topc": "top", "bottomc": "bottom"}
const FACING := {"S": "FRENTE", "W": "ESQUERDA", "N": "COSTAS", "E": "DIREITA"}
const TURN := ["S", "W", "N", "E"]
const BOX := Rect2i(146, 13, 92, 84)
const CHAR_AT := Vector2i(180, 56)

var data: Dictionary
var pal: Dictionary = {}
var cfg: Dictionary
var sheet: Texture2D
var sheet_image: Image
var floor_tex: Texture2D
var layer_cache: Dictionary = {}
var row := 0
var facing := 0
var walking := false
var pose := 0
var clock := 0.0
var scroll := Vector2i.ZERO
var hop := 0.0
var toast := 0.0
var shots := ""
var demo := false
var now := 0.0
var frame_i := 0
var script_i := 0
var timeline: Array = []
var cursor := 0.0


func _ready() -> void:
	data = _json("res://data/creator.json")
	var colors: Dictionary = _json("res://data/palette.json")["colors"]
	for k in colors:
		pal[k] = Color(String(colors[k]))
	cfg = (data["defaults"]["m"] as Dictionary).duplicate()
	floor_tex = ImageTexture.create_from_image(_load_image("res://assets/ui/floor.png"))
	var verify := ""
	for arg in OS.get_cmdline_user_args():
		if arg == "--demo":
			demo = true
		elif arg.begins_with("--shots="):
			shots = arg.substr(8)
		elif arg.begins_with("--verify="):
			verify = arg.substr(9)
	if verify != "":
		_verify(verify)
		return
	if shots != "":
		DirAccess.make_dir_recursive_absolute(shots)
	if demo:
		seed(7)
		_build_timeline()
	_rebuild()


func _json(path: String) -> Variant:
	var f := FileAccess.open(path, FileAccess.READ)
	if f == null:
		push_error("missing %s: run examples/creator24.py first" % path)
		return {}
	return JSON.parse_string(f.get_as_text())


func _load_image(path: String) -> Image:
	var img := Image.load_from_file(ProjectSettings.globalize_path(path))
	if img == null:
		push_error("missing %s: run examples/creator24.py first" % path)
		return Image.create(1, 1, false, Image.FORMAT_RGBA8)
	img.convert(Image.FORMAT_RGBA8)
	return img


# ---------------------------------------------------------------- composing (the same rules as creator24_parts.py)
func _layer_ids(c: Dictionary) -> Dictionary:
	var sleeve: String = data["sleeves"][c["torso"]]
	var out := {"head": "head:%s" % c["sex"], "torso": "torso:%s:%s" % [c["torso"], c["sex"]], "arms": "arms:%s" % sleeve,
		"armfar": "armfar:%s" % sleeve, "legs": "legs:%s" % c["legs"]}
	if c["hair"] != "bald":
		out["hair"] = "hair:%s" % c["hair"]
		if (data["hairback"] as Array).has(c["hair"]):
			out["hairback"] = "hairback:%s" % c["hair"]
	if (data["over_hair"] as Array).has(c["detail"]):
		out["detailtop"] = "detailtop:%s" % c["detail"]
	elif c["detail"] != "none":
		out["detail"] = "detail:%s" % c["detail"]
	return out


func _layer(id: String) -> Image:
	if not layer_cache.has(id):
		layer_cache[id] = _load_image("res://assets/layers/%s.png" % id.replace(":", "_"))
	return layer_cache[id]


func _compose(c: Dictionary) -> Image:
	var cell := int(data["cell"])
	var dirs: Array = data["dirs"]
	var cols := (data["anims"]["idle"]["cols"] as Array).size() + (data["anims"]["walk"]["cols"] as Array).size()
	var out := Image.create(cell * cols, cell * dirs.size(), false, Image.FORMAT_RGBA8)
	var ids := _layer_ids(c)
	for r in dirs.size():
		for slot in data["order"][dirs[r]]:
			if ids.has(slot):
				out.blend_rect(_layer(ids[slot]), Rect2i(0, r * cell, out.get_width(), cell), Vector2i(0, r * cell))
	var swap := {}
	for pair in [["skin", "skin"], ["hair", "hairc"], ["top", "topc"], ["bottom", "bottomc"]]:
		var ramp: Array = data["ramps"][pair[0]][int(c[pair[1]])]
		var keys: Array = data["keys"][pair[0]]
		swap[(pal[keys[0]] as Color).to_html(false)] = pal[ramp[1]]
		swap[(pal[keys[1]] as Color).to_html(false)] = pal[ramp[2]]
	for y in out.get_height():
		for x in out.get_width():
			var p := out.get_pixel(x, y)
			if p.a > 0.0:
				var html := p.to_html(false)
				if swap.has(html):
					out.set_pixel(x, y, swap[html])
	return out


func _rebuild() -> void:
	sheet_image = _compose(cfg)
	sheet = ImageTexture.create_from_image(sheet_image)
	queue_redraw()


func _verify(dir: String) -> void:
	var configs: Array = _json(dir + "/configs.json")
	for i in configs.size():
		_compose(configs[i]).save_png("%s/godot_%d.png" % [dir, i])
	print("verify: composed %d characters" % configs.size())
	get_tree().quit()


# ---------------------------------------------------------------- actions
func _change(key: String, step: int) -> void:
	if key == "sex":
		var other := "f" if cfg["sex"] == "m" else "m"
		cfg = (data["defaults"][other] as Dictionary).duplicate()
	elif COLOUR_ROWS.has(key):
		var n := (data["ramps"][COLOUR_ROWS[key]] as Array).size()
		cfg[key] = posmod(int(cfg[key]) + step, n)
	else:
		var list: Array = data["options"][cfg["sex"]][key]
		cfg[key] = list[posmod(list.find(cfg[key]) + step, list.size())]
	hop = 0.08                      # every change answers: a 1 px hop
	_rebuild()


func _turn(step: int) -> void:
	facing = posmod(facing + step, TURN.size())
	scroll = Vector2i.ZERO
	queue_redraw()


func _toggle_walk() -> void:
	walking = not walking
	pose = 0
	clock = 0.0
	queue_redraw()


func _random() -> void:
	for key in ["hair", "detail", "torso", "legs"]:
		var list: Array = data["options"][cfg["sex"]][key]
		cfg[key] = list[randi() % list.size()]
	for key in COLOUR_ROWS:
		cfg[key] = randi() % (data["ramps"][COLOUR_ROWS[key]] as Array).size()
	hop = 0.08
	_rebuild()


## The chosen character as data (for the game) and as a ready sprite sheet (8 columns x 4 directions).
func _save() -> void:
	var f := FileAccess.open("user://personagem.json", FileAccess.WRITE)
	f.store_string(JSON.stringify(cfg, "  "))
	sheet_image.save_png("user://personagem.png")
	print("saved %s" % ProjectSettings.globalize_path("user://personagem.png"))
	toast = 1.4
	queue_redraw()


func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventKey and event.pressed:
		match (event as InputEventKey).keycode:
			KEY_UP:
				row = posmod(row - 1, ROWS.size())
			KEY_DOWN:
				row = posmod(row + 1, ROWS.size())
			KEY_LEFT:
				_change(ROWS[row][1], -1)
			KEY_RIGHT:
				_change(ROWS[row][1], 1)
			KEY_Q:
				_turn(-1)
			KEY_E:
				_turn(1)
			KEY_SPACE:
				_toggle_walk()
			KEY_R:
				_random()
			KEY_ENTER:
				_save()
			KEY_F11:
				var full := DisplayServer.window_get_mode() == DisplayServer.WINDOW_MODE_FULLSCREEN
				DisplayServer.window_set_mode(DisplayServer.WINDOW_MODE_WINDOWED if full else DisplayServer.WINDOW_MODE_FULLSCREEN)
		queue_redraw()
	elif event is InputEventMouseButton and event.pressed and (event as InputEventMouseButton).button_index == MOUSE_BUTTON_LEFT:
		_click(Vector2i(get_local_mouse_position()))


func _buttons() -> Dictionary:
	return {"turn_l": Rect2i(146, 100, 14, 10), "turn_r": Rect2i(224, 100, 14, 10), "walk": Rect2i(146, 112, 92, 10),
		"random": Rect2i(146, 124, 46, 10), "save": Rect2i(194, 124, 44, 10)}


func _click(at: Vector2i) -> void:
	for i in ROWS.size():
		if Rect2i(3, 15 + i * 12, 138, 11).has_point(at):
			row = i
			if at.x >= 64:
				_change(ROWS[i][1], -1 if at.x < 104 else 1)
			queue_redraw()
			return
	var b := _buttons()
	if b["turn_l"].has_point(at):
		_turn(-1)
	elif b["turn_r"].has_point(at):
		_turn(1)
	elif b["walk"].has_point(at):
		_toggle_walk()
	elif b["random"].has_point(at):
		_random()
	elif b["save"].has_point(at):
		_save()


# ---------------------------------------------------------------- time
func _anim() -> Dictionary:
	return data["anims"]["walk" if walking else "idle"]


func _process(delta: float) -> void:
	if sheet == null:
		return
	now += delta
	if demo:
		while script_i < timeline.size() and now >= float(timeline[script_i][0]):
			(timeline[script_i][1] as Callable).call()
			script_i += 1
	var anim := _anim()
	clock += delta * 1000.0
	while clock >= float(anim["dur"][pose]):
		clock -= float(anim["dur"][pose])
		pose = (pose + 1) % (anim["cols"] as Array).size()
		# root motion snapped to the pose: the floor moves `adv` px when a pose starts, so a planted foot stays on it
		var adv := int(anim["adv"][pose])
		var away := {"S": Vector2i(0, -1), "N": Vector2i(0, 1), "W": Vector2i(1, 0), "E": Vector2i(-1, 0)}
		scroll += (away[TURN[facing]] as Vector2i) * adv
	hop = maxf(0.0, hop - delta)
	toast = maxf(0.0, toast - delta)
	queue_redraw()
	if shots != "":
		if frame_i > 0:           # frame 0 has not been drawn yet
			get_viewport().get_texture().get_image().save_png("%s/f%05d.png" % [shots, frame_i - 1])
		frame_i += 1


func _at(dt: float, what: Callable) -> void:
	timeline.append([cursor, what])
	cursor += dt


## Change `key` several times, one every `dt` seconds (a lambda would copy the clock, so it lives in a member).
func _show(key: String, row_i: int, times: int, dt: float) -> void:
	for i in times:
		_at(dt, _pick.bind(key, row_i))


func _pick(key: String, row_i: int) -> void:
	row = row_i
	_change(key, 1)


func _build_timeline() -> void:
	cursor = 1.2
	for i in 4:
		_at(0.6, _turn.bind(1))
	_at(0.1, _turn.bind(1))              # side view first: that is where the walk can be judged
	_at(1.8, _toggle_walk)
	for d in [1.3, 1.6, 1.1, 0.9]:
		_at(d, _turn.bind(1))
	_at(0.3, _toggle_walk)
	_show("hair", 1, 6, 0.34)
	_show("detail", 2, 4, 0.45)
	_show("torso", 3, 3, 0.45)
	_show("legs", 4, 2, 0.45)
	_show("skin", 5, 2, 0.35)
	_show("topc", 7, 3, 0.3)
	_show("sex", 0, 1, 0.9)
	_show("legs", 4, 4, 0.45)
	_show("hair", 1, 4, 0.4)
	_show("detail", 2, 3, 0.45)
	_at(0.2, _toggle_walk)
	for i in 3:
		_at(1.3, _turn.bind(1))
	for i in 4:
		_at(0.55, _random)
	_at(1.6, _save)
	_at(0.0, _quit)


func _quit() -> void:
	get_tree().quit()


# ---------------------------------------------------------------- drawing
func _glyph(at: Vector2i, bits: String, c: Color) -> void:
	var lines := bits.split(" ")
	for y in lines.size():
		for x in 5:
			if lines[y][x] == "1":
				draw_rect(Rect2(at.x + x, at.y + y, 1, 1), c)


func _text(at: Vector2i, text: String, c: Color) -> void:
	var x := at.x
	for ch in text:
		if ACCENT.has(ch):
			var a: Array = ACCENT[ch]
			_glyph(Vector2i(x, at.y), FONT[a[0]], c)
			_glyph(Vector2i(x, at.y + 7 if a[2] else at.y - 2), a[1], c)
		else:
			_glyph(Vector2i(x, at.y), FONT.get(ch, FONT[" "]), c)
		x += 6


func _centred(cx: int, y: int, text: String, c: Color) -> void:
	_text(Vector2i(cx - (text.length() * 6 - 1) / 2, y), text, c)


func _panel(r: Rect2i, fill: Color) -> void:
	draw_rect(Rect2(r), pal["ink"])
	draw_rect(Rect2(r.grow(-1)), fill)


func _draw() -> void:
	if sheet == null:
		return
	draw_rect(Rect2(0, 0, 240, 135), pal["night"])
	_centred(120, 3, "CRIAR PERSONAGEM", pal["amber1"])
	_panel(Rect2i(2, 13, 140, 120), pal["slate"])
	for i in ROWS.size():
		var y := 17 + i * 12
		var key: String = ROWS[i][1]
		var on := i == row
		if on:
			draw_rect(Rect2(3, y - 2, 138, 11), pal["ink"])
		var c: Color = pal["glint"] if on else pal["bone2"]
		_text(Vector2i(6, y), ROWS[i][0], c)
		_text(Vector2i(68, y), "<", pal["amber2"])
		_text(Vector2i(133, y), ">", pal["amber2"])
		if COLOUR_ROWS.has(key):
			var ramp: Array = data["ramps"][COLOUR_ROWS[key]][int(cfg[key])]
			_panel(Rect2i(92, y - 1, 26, 9), pal[ramp[1]])
			draw_rect(Rect2(108, y, 9, 7), pal[ramp[2]])
		else:
			_centred(104, y, data["label"][cfg[key]], c)
	_draw_preview()
	var b := _buttons()
	for name in b:
		_panel(b[name], pal["slate"])
	_text(Vector2i(151, 101), "<", pal["amber2"])
	_text(Vector2i(228, 101), ">", pal["amber2"])
	_centred(192, 101, FACING[TURN[facing]], pal["glint"])
	_centred(192, 113, "PARAR" if walking else "ANDAR", pal["glint"])
	_centred(169, 125, "SORTEAR", pal["bone2"])
	_centred(216, 125, "SALVAR", pal["bone2"])


func _draw_preview() -> void:
	_panel(Rect2i(BOX.position - Vector2i.ONE, BOX.size + Vector2i(2, 2)), pal["bone2"])
	var cell := int(data["cell"])
	var off := Vector2i(posmod(scroll.x, cell), posmod(scroll.y, cell))
	for ty in range(off.y - cell, BOX.size.y, cell):
		for tx in range(off.x - cell, BOX.size.x, cell):
			var tile := Rect2i(tx, ty, cell, cell).intersection(Rect2i(Vector2i.ZERO, BOX.size))
			if tile.has_area():
				draw_texture_rect_region(floor_tex, Rect2(Rect2i(BOX.position + tile.position, tile.size)),
					Rect2(Rect2i(tile.position - Vector2i(tx, ty), tile.size)))
	var lift := 1 if hop > 0.0 else 0
	# contact shadow touching the base row
	for yy in 3:
		var w := 14 if yy == 1 else 10
		draw_rect(Rect2(CHAR_AT.x + 12 - w / 2, CHAR_AT.y + 21 + yy, w, 1), pal["bone3"])
	var anim := _anim()
	var col := int(anim["cols"][pose])
	var dir_row: int = (data["dirs"] as Array).find(TURN[facing])
	draw_texture_rect_region(sheet, Rect2(CHAR_AT.x, CHAR_AT.y - lift, cell, cell), Rect2(col * cell, dir_row * cell, cell, cell))
	if toast > 0.0:
		var r := Rect2i(BOX.position.x + 24, BOX.position.y + 6, 44, 13)
		_panel(r, pal["leaf3"])
		_centred(BOX.position.x + 46, BOX.position.y + 9, "SALVO!", pal["glint"])
