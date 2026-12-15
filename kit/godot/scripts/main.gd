## Arena scene: wires the rules (sim.gd) to the views. Everything is drawn into a SubViewport at the NATIVE resolution
## (320x180) and shown at the largest WHOLE multiple that fits the window: one art pixel is always an exact block.
##   Play:   godot --path kit/godot
##   Record: godot --path kit/godot --fixed-fps 50 -- --demo --shots=<dir> [--seconds=12]
extends Node

const KD = preload("res://scripts/kit_data.gd")
const Sim = preload("res://scripts/sim.gd")
const CharView = preload("res://scripts/char_view.gd")
const FxLayer = preload("res://scripts/fx_layer.gd")
const Fx = preload("res://scripts/fx.gd")
const Hud = preload("res://scripts/hud.gd")
const FLASH_SHADER = preload("res://scripts/flash.gdshader")
const ArenaMap = preload("res://scripts/arena_map.gd")
const PropView = preload("res://scripts/prop_view.gd")
const SCENERY_SHADER = preload("res://scripts/scenery.gdshader")

const VIEW := Vector2i(320, 180)
const WORLD := Vector2i(480, 320)
const SUBSTEP := 1.0 / 120.0                 # rules never advance more than this at once
const WAVES := [
	["skeleton", "goblin", "goblin"],
	["skeleton", "skeleton", "goblin", "knight"],
	["goblin", "goblin", "goblin", "knight", "skeleton"],
]

var container: SubViewportContainer
var vp: SubViewport
var world: Node2D
var actors_node: Node2D
var shadows: Node2D
var bars: Node2D
var hud: Hud
var fx: Fx
var sim: Sim
var views: Dictionary = {}
var prop_views: Dictionary = {}
var map: ArenaMap
var water_node: Node2D
var _water_frame := -1
var _shallow_corners: Array = []
var _deep_corners: Array = []
var now := 0.0
var wave := 0
var wave_clear_t := -1.0
var hero_dead_t := -1.0
var mouse_t := -10.0
var _last_mouse := Vector2.ZERO
# demo / recording
var demo := false
var shots := ""
var demo_seconds := 12.0
var frame_i := 0
const CHORES := ["tree", "rock", "wade", "hide"]   # demo script before the fight (shows off the scenery)
var chore := CHORES.size()                   # index into CHORES; CHORES.size() = fight
var chore_target = null
var chore_done_t := -1.0


func _ready() -> void:
	for arg in OS.get_cmdline_user_args():
		if arg == "--demo":
			demo = true
		elif arg.begins_with("--shots="):
			shots = arg.substr(8)
		elif arg.begins_with("--seconds="):
			demo_seconds = float(arg.substr(10))
	if shots != "":
		DirAccess.make_dir_recursive_absolute(shots)
	_build_input()
	map = ArenaMap.new(7)
	_build_scene()
	sim = Sim.new()
	sim.blocked_fn = map.is_deep_at          # deep water stops the feet; shallow water only hides them
	for rec in map.props:
		var o = sim.add_prop(rec["id"], rec["pos"])
		var pv := PropView.new()
		pv.setup(o, SCENERY_SHADER)
		actors_node.add_child(pv)             # same y-sorted layer as the actors: order by BASE row
		prop_views[o.id] = pv
	var h := sim.spawn_hero(Vector2(WORLD.x / 2, WORLD.y / 2 + 12))
	if demo:
		h.hp = 150.0
		h.max_hp = 150.0
		chore = 0
	_add_view(h)
	hud.weapons = sim.weapons
	hud.weapon_ids = sim.weapon_order
	if chore >= CHORES.size():
		_next_wave()
	get_tree().root.size_changed.connect(_fit)
	_fit()


# ------------------------------------------------------------------ scene
func _build_scene() -> void:
	container = SubViewportContainer.new()
	container.stretch = true
	container.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	add_child(container)
	vp = SubViewport.new()
	vp.snap_2d_transforms_to_pixel = true
	vp.snap_2d_vertices_to_pixel = true
	vp.canvas_item_default_texture_filter = Viewport.DEFAULT_CANVAS_ITEM_TEXTURE_FILTER_NEAREST
	container.add_child(vp)
	world = Node2D.new()
	vp.add_child(world)
	var ground := Sprite2D.new()
	ground.centered = false
	ground.texture = ImageTexture.create_from_image(map.ground_image())    # composed ONCE: tiles, dirt, bank, walls
	ground.z_index = -10
	world.add_child(ground)
	var decor := Node2D.new()                # flat things on the ground: drawn once, never redrawn
	decor.z_index = -9
	decor.draw.connect(_draw_decor.bind(decor))
	world.add_child(decor)
	_shallow_corners = map.corners_of(map.water)
	_deep_corners = map.corners_of(map.deep)
	water_node = Node2D.new()                # the only animated ground: redrawn when its 4-frame clock ticks
	water_node.z_index = -8
	water_node.draw.connect(_draw_water)
	world.add_child(water_node)
	shadows = Node2D.new()
	shadows.z_index = -6
	shadows.draw.connect(_draw_shadows)
	world.add_child(shadows)
	var fx_ground := FxLayer.new()
	fx_ground.z_index = -5
	world.add_child(fx_ground)
	actors_node = Node2D.new()
	actors_node.y_sort_enabled = true
	world.add_child(actors_node)
	var fx_world := FxLayer.new()
	fx_world.z_index = 1
	world.add_child(fx_world)
	bars = Node2D.new()
	bars.z_index = 2
	bars.draw.connect(_draw_bars)
	world.add_child(bars)
	var fx_top := FxLayer.new()
	fx_top.z_index = 3
	world.add_child(fx_top)
	var ui := CanvasLayer.new()
	vp.add_child(ui)
	var flash := ColorRect.new()
	flash.size = Vector2(VIEW)
	flash.visible = false
	flash.mouse_filter = Control.MOUSE_FILTER_IGNORE
	ui.add_child(flash)
	hud = Hud.new()
	ui.add_child(hud)
	fx = Fx.new()
	add_child(fx)
	fx.setup(fx_ground, fx_world, fx_top, world, flash)
	fx.lights_enabled = false            # daylight arena: see fx.gd


## Largest whole scale that fits; the native image is centred with black bars. Never a fractional scale.
func _fit() -> void:
	var win := get_viewport().get_visible_rect().size
	var s := maxi(1, mini(int(win.x) / VIEW.x, int(win.y) / VIEW.y))
	container.stretch_shrink = s
	container.size = Vector2(VIEW * s)
	container.position = ((win - container.size) / 2.0).floor()


func _add_view(a) -> void:
	var v := CharView.new()
	v.setup(a, sim.weapons, FLASH_SHADER)
	actors_node.add_child(v)
	views[a.id] = v


func _spawn_ok(p: Vector2) -> bool:
	if map.is_water_at(p):
		return false
	for o in sim.props:
		if o.block_radius() > 0.0 and o.pos.distance_to(p) < o.block_radius() + 10.0:
			return false
	return true


func _next_wave() -> void:
	for id in sim.remove_dead():
		views[id].queue_free()
		views.erase(id)
	var list: Array = WAVES[wave % WAVES.size()]
	wave += 1
	hud.wave = wave
	var rng := RandomNumberGenerator.new()
	rng.seed = wave * 31
	for i in list.size():
		var p := Vector2.ZERO
		for attempt in 24:                   # never inside water or a prop
			var ang := TAU * float(i) / list.size() + rng.randf_range(-0.3, 0.3) + attempt * 0.4
			p = sim.hero.pos + Vector2(cos(ang), sin(ang) * 0.8) * rng.randf_range(60.0, 100.0)
			p = p.clamp(Sim.ARENA.position + Vector2(8, 8), Sim.ARENA.end - Vector2(8, 8))
			if _spawn_ok(p):
				break
		var a := sim.spawn_enemy(list[i], p)
		_add_view(a)
		fx.play(["spawn"], {"pos": p + Vector2(0, -6), "dir": Vector2.ZERO, "power": 0.5, "now": now})


# ------------------------------------------------------------------ input
func _build_input() -> void:
	var keys := {"up": [KEY_W, KEY_UP], "down": [KEY_S, KEY_DOWN], "left": [KEY_A, KEY_LEFT], "right": [KEY_D, KEY_RIGHT],
		"attack": [KEY_J, KEY_SPACE]}
	for action in keys:
		InputMap.add_action(action, 0.2)
		for k in keys[action]:
			var e := InputEventKey.new()
			e.physical_keycode = k
			InputMap.action_add_event(action, e)
	var m := InputEventMouseButton.new()
	m.button_index = MOUSE_BUTTON_LEFT
	InputMap.action_add_event("attack", m)
	for i in 5:
		InputMap.add_action("weapon_%d" % (i + 1))
		var e := InputEventKey.new()
		e.physical_keycode = KEY_1 + i
		InputMap.action_add_event("weapon_%d" % (i + 1), e)


func _player_input() -> void:
	var move := Input.get_vector("left", "right", "up", "down")
	var mouse := vp.get_mouse_position() - world.position
	if vp.get_mouse_position() != _last_mouse:
		_last_mouse = vp.get_mouse_position()
		mouse_t = now
	# aim at the mouse while it is in use; with the keyboard only, aim where you walk
	var aim := mouse - (sim.hero.pos + Vector2(0, -7)) if now - mouse_t < 1.5 else move
	if aim == Vector2.ZERO:
		aim = sim.hero.facing
	sim.set_input(move, aim)
	if Input.is_action_pressed("attack"):
		sim.press_attack()
	for i in 5:
		if Input.is_action_just_pressed("weapon_%d" % (i + 1)):
			sim.select_weapon(i)


## Scripted player for recordings: walks to the nearest enemy, swings, changes weapon every few seconds.
func _demo_input() -> void:
	if chore < CHORES.size():
		_demo_chore()
		return
	sim.select_weapon(int(now / 2.6) % sim.weapon_order.size())
	var best = null
	var best_d := INF
	for a in sim.actors:
		if a != sim.hero and a.state != "dead":
			var d: float = a.pos.distance_to(sim.hero.pos)
			if d < best_d:
				best_d = d
				best = a
	if best == null:
		sim.set_input(Vector2.ZERO, sim.hero.facing)
		return
	var to: Vector2 = best.pos - sim.hero.pos
	var reach: float = sim.weapons[sim.hero.weapon_id]["range"]
	var move := to.normalized() if best_d > reach * 0.7 else Vector2.ZERO
	sim.set_input(move, to)
	if best_d <= reach * 0.9:
		sim.press_attack()


## Demo chores before the fight: fell the nearest tree with the axe, break the nearest rock with the mace, wade
## through shallow water (feet hidden, foam), stand behind a crown (it dissolves).
func _demo_chore() -> void:
	var kind: String = CHORES[chore]
	if kind == "wade" or kind == "hide":
		if chore_target == null:
			chore_target = _wade_spot() if kind == "wade" else _hide_spot()
		var to: Vector2 = chore_target - sim.hero.pos
		if to.length() > 1.5 and chore_done_t < 0.0:
			sim.set_input(to.normalized(), to)
		else:
			sim.set_input(Vector2.ZERO, Vector2.DOWN)
			if chore_done_t < 0.0:
				chore_done_t = now
			elif now - chore_done_t > 1.2:
				_next_chore()
		return
	sim.select_weapon(sim.weapon_order.find("axe" if kind == "tree" else "mace"))
	if chore_target == null:
		var best_d := INF
		for o in sim.props:
			if o.state == "standing" and o.def["tag"] == kind and o.pos.distance_to(sim.hero.pos) < best_d:
				best_d = o.pos.distance_to(sim.hero.pos)
				chore_target = o
		if chore_target == null:
			_next_chore()
			return
	var o = chore_target
	if o.state != "standing":
		sim.set_input(Vector2.ZERO, sim.hero.facing)
		if chore_done_t < 0.0:
			chore_done_t = now
		elif now - chore_done_t > 1.6:        # let the fall / the rubble read before moving on
			_next_chore()
		return
	var side := -1.0 if sim.hero.pos.x < o.pos.x else 1.0
	var spot: Vector2 = o.pos + Vector2(side * (o.radius + 9.0), 0)
	var to := spot - sim.hero.pos
	if to.length() > 1.5:
		sim.set_input(to.normalized(), to)
	else:
		sim.set_input(Vector2.ZERO, o.pos - sim.hero.pos)
		sim.press_attack()


## Centre of the shallow tile (water, not deep) nearest to the hero.
func _wade_spot() -> Vector2:
	var best := sim.hero.pos
	var best_d := INF
	for t in map.water:
		if map.deep.has(t):
			continue
		var c := Vector2(t * ArenaMap.T) + Vector2(8, 10)
		if c.distance_to(sim.hero.pos) < best_d:
			best_d = c.distance_to(sim.hero.pos)
			best = c
	return best


## Just behind (north of) the nearest standing tree, so its crown covers the hero.
func _hide_spot() -> Vector2:
	var best := sim.hero.pos
	var best_d := INF
	for o in sim.props:
		if o.state == "standing" and o.def["sheet"] == "tree" and o.pos.distance_to(sim.hero.pos) < best_d:
			best_d = o.pos.distance_to(sim.hero.pos)
			best = o.pos + Vector2(0, -16)
	return best


func _next_chore() -> void:
	chore += 1
	chore_target = null
	chore_done_t = -1.0
	if chore >= CHORES.size():
		_next_wave()


# ------------------------------------------------------------------ frame
func _process(delta: float) -> void:
	var dt := minf(delta, 0.05)
	now += dt
	if demo:
		_demo_input()
	else:
		_player_input()
	var n := int(ceil(dt / SUBSTEP - 0.0001))
	for i in n:
		sim.step(dt / n)
	_handle_events()
	for id in views:
		var v: CharView = views[id]
		v.wading = map.is_water_at(v.actor.pos)
		v.advance(dt)
		if v.stepped:
			var surface := "step.water" if v.wading else ("step.dirt" if map.is_dirt_at(v.actor.pos) else "step.grass")
			fx.play([surface], {"pos": v.actor.pos, "dir": Vector2.ZERO, "power": 0.3, "now": now})
	for id in prop_views:
		var pv: PropView = prop_views[id]
		pv.fade = _hides_someone(pv.prop)
		pv.advance(dt)
	var wf := int(now * 6.0) % 4
	if wf != _water_frame:
		_water_frame = wf
		water_node.queue_redraw()
	fx.update(dt, now)
	_flow()
	# camera: follow the hero in whole pixels, kept inside the world, then the shake (also whole pixels)
	var cam := (sim.hero.pos - Vector2(VIEW) / 2.0).round()
	cam = cam.clamp(Vector2.ZERO, Vector2(WORLD - VIEW))
	world.position = -cam + Vector2(fx.shake_offset(now))
	hud.hp = maxf(0.0, sim.hero.hp)
	hud.max_hp = sim.hero.max_hp
	hud.hurt_age = views[sim.hero.id].hit_age
	hud.selected = sim.weapon_order.find(sim.hero.weapon_id)
	hud.queue_redraw()
	shadows.queue_redraw()
	bars.queue_redraw()
	if shots != "":
		_capture()


func _handle_events() -> void:
	for e in sim.events:
		var ctx := {"pos": e["pos"], "dir": e["dir"], "power": e["power"], "now": now}
		match String(e["type"]):
			"swing":
				fx.play(["swing." + e["weapon"]], ctx)
			"impact":
				if shots != "":
					print("impact frame=%d weapon=%s target=%s" % [frame_i, e["weapon"], e["tag"]])
				fx.play(["impact.weapon." + e["weapon"], "impact.material." + e["material"], "impact.tag." + e["tag"]], ctx)
				if e.has("target") and views.has(e["target"]):
					views[e["target"]].on_hit(e["dir"], e["power"])
			"prop":
				if shots != "":
					print("prop frame=%d %s" % [frame_i, e["fx"]])
				fx.play([e["fx"]], ctx)
			"telegraph":
				ctx["pos"] = e["pos"] + Vector2(0, -16)
				fx.play(["telegraph." + e["tag"]], ctx)
			"death":
				var key: String = "death." + e["tag"]
				fx.play([key if fx.effects.has(key) else "death.generic"], ctx)
			"respawn":
				fx.play(["spawn"], ctx)
	sim.events.clear()


## Waves and the hero's return: scene flow, not combat rules.
func _flow() -> void:
	if chore < CHORES.size():
		return
	if sim.hero.state == "dead":
		if hero_dead_t < 0.0:
			hero_dead_t = now
		elif now - hero_dead_t > 1.6:
			hero_dead_t = -1.0
			sim.revive_hero()
	if sim.alive_enemy_count() == 0:
		if wave_clear_t < 0.0:
			wave_clear_t = now
		elif now - wave_clear_t > 1.8:
			wave_clear_t = -1.0
			_next_wave()


func _draw_shadows() -> void:
	for id in views:
		var a = views[id].actor
		if (a.state == "dead" and a.kind != "hero") or views[id].wading:
			continue
		_shadow(a.pos.round(), 6, 2)
	for o in sim.props:
		if o.state == "standing" or o.state == "falling":
			_shadow(o.pos.round(), int(o.def["shadow"][0]), int(o.def["shadow"][1]))
		elif o.state == "fallen":
			_shadow(o.pos.round(), 5, 1)


## Contact shadow: an ellipse that TOUCHES the base row, never floating below it. The ground's darkest tone, so it
## stays inside the palette: grass shadow on grass, earth shadow on dirt.
func _shadow(base: Vector2, rx: int, ry: int) -> void:
	var c := KD.color("earth4" if map.is_dirt_at(base) else "leaf4")
	for y in range(-ry, ry + 1):
		for x in range(-rx, rx + 1):
			if pow(x / float(rx), 2) + pow(y / float(ry), 2) <= 1.0:
				shadows.draw_rect(Rect2(base.x + x, base.y + y, 1, 1), c)


## True when the hero stands BEHIND this tree's crown (drawn before it): the crown dissolves in a checkerboard.
func _hides_someone(o) -> bool:
	if o.def["sheet"] != "tree" or o.state != "standing":
		return false
	var d: Vector2 = sim.hero.pos - o.pos
	return d.y < -2.0 and d.y > -44.0 and absf(d.x) < 18.0


func _draw_decor(node: Node2D) -> void:
	var tex := KD.tex("world/decor.png")
	for d in map.decor:
		node.draw_texture_rect_region(tex, Rect2(Vector2(d["pos"]), Vector2(16, 16)), Rect2(d["variant"] * 16, d["kind"] * 16, 16, 16))


## Dual grid: one corner piece where four tiles meet. Shallow everywhere there is water, deep on top of it.
func _draw_water() -> void:
	for layer in [["world/shallow.png", _shallow_corners], ["world/deep.png", _deep_corners]]:
		var tex := KD.tex(layer[0])
		for c in layer[1]:
			water_node.draw_texture_rect_region(tex, Rect2(Vector2(c[0] * 16 - Vector2i(8, 8)), Vector2(16, 16)),
				Rect2(c[1] * 16, _water_frame * 16, 16, 16))


func _draw_bars() -> void:
	for id in views:
		var a = views[id].actor
		if a.kind == "hero" or a.state == "dead" or a.hp >= a.max_hp:
			continue
		var p: Vector2 = a.pos.round() + Vector2(-5, -19)
		bars.draw_rect(Rect2(p, Vector2(10, 3)), KD.color("ink"))
		bars.draw_rect(Rect2(p + Vector2(1, 1), Vector2(roundf(8.0 * a.hp / a.max_hp), 1)), KD.color("blood1"))


func _capture() -> void:
	if frame_i > 0:          # frame 0 has not been drawn yet
		var img := vp.get_texture().get_image()
		img.save_png("%s/f%05d.png" % [shots, frame_i - 1])
	frame_i += 1
	if now >= demo_seconds:
		get_tree().quit()
