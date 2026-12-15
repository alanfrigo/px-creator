## Game rules only: no nodes, no drawing, no sound. It moves actors, resolves hits and hit-stop, and emits EVENTS.
## Presentation (views, effects) reads the events and never decides damage or timing.
extends RefCounted

const KD = preload("res://scripts/kit_data.gd")

const HERO_SPEED := 72.0          # px/s, full speed on the first step and zero on release: no inertia
const HERO_INVULN := 0.45
const HERO_HP := 60.0
const ARENA := Rect2(38, 40, 404, 244)  # inside the walls (their front face included)
const FALL_TIME := 0.9            # a felled tree creaks, then lands this much later
const PROP_ID0 := 10000           # prop ids never collide with actor ids


## A scenery object the rules know about (tree, rock, bush): it has hp, blocks movement, and changes state when it
## breaks. How it looks is presentation (prop_view.gd); the numbers come from data/props.json.
class Prop:
	var id: int
	var def: Dictionary
	var pos: Vector2              # the BASE (trunk foot), same convention as an actor's feet
	var hp := 1.0
	var max_hp := 1.0
	var radius := 4.0
	var state := "standing"       # standing | falling | fallen | broken | gone
	var t := 0.0
	var fall_dir := 1.0
	var hit_seq := 0              # bumps on every hit, so the view can flash without an event of its own

	## Damage frame 0 (intact), 1, 2 from the hp fraction.
	func stage() -> int:
		var f := hp / max_hp
		return 0 if f > 0.66 else (1 if f > 0.33 else 2)

	func block_radius() -> float:
		match state:
			"standing", "falling":
				return radius
			"fallen":
				return 3.0            # the stump
		return 0.0


class Actor:
	var id: int
	var kind: String              # "hero" or an enemy id
	var char_id: String
	var pos: Vector2
	var facing := Vector2.DOWN
	var hp := 1.0
	var max_hp := 1.0
	var speed := 0.0
	var radius := 5.0
	var freeze := 0.0             # hit-stop: while > 0 this actor (and only this one) does not advance
	var state := "idle"           # idle | walk | attack | hurt | dead
	var t := 0.0                  # time in the current state
	var atk: Dictionary = {}      # timings of the attack in progress (weapon or enemy record)
	var hit_done := false
	var invuln := 0.0
	var dead_t := 0.0
	var def: Dictionary = {}
	var weapon_id := ""


var weapons: Dictionary
var enemy_defs: Dictionary
var actors: Array = []
var hero: Actor
var events: Array = []
var _next_id := 1
var _attack_buffer := 0.0
var _move := Vector2.ZERO
var _aim := Vector2.DOWN
var weapon_order: Array = []
var prop_defs: Dictionary
var props: Array = []
var blocked_fn: Callable          # optional: func(pos) -> bool, true where feet may not stand (deep water)
var _next_prop := PROP_ID0


func _init() -> void:
	weapons = KD.list_by_id("data/weapons.json", "weapons")
	enemy_defs = KD.list_by_id("data/enemies.json", "enemies")
	for w in KD.json("data/weapons.json")["weapons"]:
		weapon_order.append(w["id"])
	prop_defs = KD.list_by_id("data/props.json", "props")


func add_prop(id: String, p: Vector2) -> Prop:
	var d: Dictionary = prop_defs[id]
	var o := Prop.new()
	o.id = _next_prop
	_next_prop += 1
	o.def = d
	o.pos = p
	o.hp = float(d["hp"])
	o.max_hp = o.hp
	o.radius = float(d["radius"])
	props.append(o)
	return o


func spawn_hero(p: Vector2) -> Actor:
	hero = _new("hero", "hero", p)
	hero.hp = HERO_HP
	hero.max_hp = HERO_HP
	hero.speed = HERO_SPEED
	hero.weapon_id = weapon_order[0]
	return hero


func spawn_enemy(id: String, p: Vector2) -> Actor:
	var d: Dictionary = enemy_defs[id]
	var a := _new(id, d["char"], p)
	a.def = d
	a.hp = d["hp"]
	a.max_hp = d["hp"]
	a.speed = d["speed"]
	a.weapon_id = d["weapon"]
	a.facing = Vector2.LEFT
	return a


func _new(kind: String, char_id: String, p: Vector2) -> Actor:
	var a := Actor.new()
	a.id = _next_id
	_next_id += 1
	a.kind = kind
	a.char_id = char_id
	a.pos = p
	actors.append(a)
	return a


# ------------------------------------------------------------------ input (set once per frame by the scene)
func set_input(move: Vector2, aim: Vector2) -> void:
	_move = move.limit_length(1.0)
	if aim.length() > 0.5:
		_aim = aim.normalized()


func press_attack() -> void:
	_attack_buffer = 0.18          # a press is remembered briefly, so a click during recovery still chains


func select_weapon(i: int) -> void:
	if i >= 0 and i < weapon_order.size() and hero.state != "attack":
		hero.weapon_id = weapon_order[i]


# ------------------------------------------------------------------ step
func step(dt: float) -> void:
	_attack_buffer = maxf(0.0, _attack_buffer - dt)
	for a in actors:
		a.invuln = maxf(0.0, a.invuln - dt)
		if a.freeze > 0.0:
			a.freeze = maxf(0.0, a.freeze - dt)
			continue
		a.t += dt
		if a.state == "dead":
			a.dead_t += dt
			continue
		if a == hero:
			_step_hero(a, dt)
		else:
			_step_enemy(a, dt)
	_separate()
	for a in actors:
		if a.state != "dead":
			_push_out(a)
	for p in props:
		p.t += dt
		if p.state == "falling" and p.t >= FALL_TIME:
			p.state = "fallen"          # lands: the stump stays where the tree stood
			p.t = 0.0
			events.append({"type": "prop", "fx": "prop.fall", "pos": p.pos + Vector2(p.fall_dir * 30.0, -4.0),
				"dir": Vector2(p.fall_dir, 0), "power": 1.0, "prop": p.id})


func _step_hero(a: Actor, dt: float) -> void:
	if a.state == "attack":
		_step_attack(a, [_alive_enemies()])
		return
	if a.state == "hurt" and a.t < 0.12:
		return
	if _attack_buffer > 0.0:
		_attack_buffer = 0.0
		a.facing = _aim
		_start_attack(a, weapons[a.weapon_id])
		return
	if _move != Vector2.ZERO:
		_move_actor(a, _move * a.speed * dt)
		a.facing = _aim if _aim != Vector2.ZERO else _move
		_set_state(a, "walk")
	else:
		a.facing = _aim
		_set_state(a, "idle")


func _step_enemy(a: Actor, dt: float) -> void:
	var d: Dictionary = a.def
	if a.state == "attack":
		_step_attack(a, [[hero] if hero.state != "dead" else []])
		return
	if a.state == "hurt" and a.t < 0.25:
		return
	var to_hero := hero.pos - a.pos
	var dist := to_hero.length()
	if hero.state == "dead" or dist > float(d["aggro"]):
		_set_state(a, "idle")
		return
	a.facing = to_hero.normalized()
	if dist <= float(d["reach"]):
		_start_attack(a, d)
		events.append({"type": "telegraph", "tag": d["tag"], "pos": a.pos, "dir": a.facing, "power": d["power"]})
		return
	_move_actor(a, a.facing * a.speed * dt)
	_set_state(a, "walk")


func _start_attack(a: Actor, timing: Dictionary) -> void:
	a.atk = timing
	a.hit_done = false
	_set_state(a, "attack")


func _step_attack(a: Actor, target_lists: Array) -> void:
	var w: float = a.atk["windup"]
	var act: float = a.atk["active"]
	var rec: float = a.atk["recovery"]
	if not a.hit_done and a.t >= w:
		a.hit_done = true      # damage and every effect happen at the START of the active phase, in the same step
		var wid := a.weapon_id
		events.append({"type": "swing", "weapon": wid, "pos": a.pos + a.facing * 4.0 + Vector2(0, -7), "dir": a.facing,
			"power": _power(a), "actor": a.id})
		for targets in target_lists:
			for tg in targets:
				_try_hit(a, tg)
		if a == hero:
			_try_hit_prop(a)
	if a.t >= w + act + rec:
		_set_state(a, "idle")


func _power(a: Actor) -> float:
	return float(weapons[a.weapon_id]["power"]) if a == hero else float(a.def["power"])


func _try_hit(a: Actor, tg: Actor) -> void:
	if tg.state == "dead" or tg.invuln > 0.0:
		return
	var reach: float = (weapons[a.weapon_id]["range"] if a == hero else a.def["reach"]) + tg.radius
	var arc: float = weapons[a.weapon_id]["arc"] if a == hero else 90.0
	var d := tg.pos - a.pos
	if d.length() > reach:
		return
	if d.length() > 2.0 and rad_to_deg(absf(a.facing.angle_to(d))) > arc * 0.5:
		return
	var dmg: float = weapons[a.weapon_id]["damage"] if a == hero else a.def["damage"]
	var hitstop: float = weapons[a.weapon_id]["hitstop"] if a == hero else a.def["hitstop"]
	tg.hp -= dmg
	a.freeze = maxf(a.freeze, hitstop)                  # hit-stop on BOTH actors, never on the whole world
	tg.freeze = maxf(tg.freeze, hitstop)
	var material: String = "flesh" if tg == hero else String(tg.def["material"])
	var tag: String = "hero" if tg == hero else String(tg.def["tag"])
	events.append({"type": "impact", "weapon": a.weapon_id, "material": material, "tag": tag, "pos": tg.pos - a.facing * 5.0 + Vector2(0, -7),   # the CONTACT edge, so the burst never hides the target
		"dir": a.facing, "power": _power(a), "target": tg.id})
	if tg == hero:
		tg.invuln = HERO_INVULN
	if tg.hp <= 0.0:
		_set_state(tg, "dead")
		events.append({"type": "death", "tag": tag, "pos": tg.pos, "dir": a.facing, "power": 1.0, "target": tg.id})
	elif tg == hero or not bool(tg.def.get("poise", false)) or tg.state != "attack":
		_set_state(tg, "hurt")
		tg.facing = -a.facing


## One swing hits at most ONE prop (the nearest in reach and arc). Damage is scaled by the weapon's "vs" table
## (axe x2 on wood, mace x2 on stone): the right tool is the fast one, every tool still works.
func _try_hit_prop(a: Actor) -> void:
	var w: Dictionary = weapons[a.weapon_id]
	var best: Prop = null
	var best_d := INF
	for p in props:
		if p.state != "standing":
			continue
		var d: Vector2 = p.pos - a.pos
		if d.length() > float(w["range"]) + p.radius or d.length() >= best_d:
			continue
		if d.length() > 2.0 and rad_to_deg(absf(a.facing.angle_to(d))) > float(w["arc"]) * 0.5:
			continue
		best = p
		best_d = d.length()
	if best == null:
		return
	var p := best
	var material := String(p.def["material"])
	var mult := float(w.get("vs", {}).get(material, 1.0))
	p.hp -= float(w["damage"]) * mult
	p.hit_seq += 1
	a.freeze = maxf(a.freeze, float(w["hitstop"]) * 0.8)     # a prop does not stop, but the hand still feels it
	var contact := p.pos - a.facing * p.radius + Vector2(0, -8)
	events.append({"type": "impact", "weapon": a.weapon_id, "material": material, "tag": String(p.def["tag"]),
		"pos": contact, "dir": a.facing, "power": _power(a) * clampf(mult, 0.5, 1.5), "prop": p.id})
	if p.hp > 0.0:
		return
	p.t = 0.0
	if bool(p.def.get("falls", false)):
		p.state = "falling"
		p.fall_dir = 1.0 if p.pos.x >= a.pos.x else -1.0     # away from whoever felled it
		events.append({"type": "prop", "fx": "prop.creak", "pos": p.pos + Vector2(0, -20), "dir": a.facing, "power": 1.0, "prop": p.id})
	elif p.def.has("rubble"):
		p.state = "broken"
		events.append({"type": "prop", "fx": "prop.break", "pos": p.pos + Vector2(0, -6), "dir": a.facing, "power": 1.0, "prop": p.id})
	else:
		p.state = "gone"
		events.append({"type": "prop", "fx": "prop.shred", "pos": p.pos + Vector2(0, -5), "dir": a.facing, "power": 0.8, "prop": p.id})


## Move one axis at a time, so an actor walking diagonally into deep water or a wall SLIDES along it.
func _move_actor(a: Actor, d: Vector2) -> void:
	for axis in [Vector2(d.x, 0), Vector2(0, d.y)]:
		var np: Vector2 = (a.pos + axis).clamp(ARENA.position, ARENA.end)
		if not _blocked(np):
			a.pos = np


func _blocked(p: Vector2) -> bool:
	return blocked_fn.is_valid() and bool(blocked_fn.call(p))


## Props are round obstacles around their base: push the actor out to the rim (it slides around trunks and rocks).
func _push_out(a: Actor) -> void:
	for p in props:
		var r: float = p.block_radius()
		if r <= 0.0:
			continue
		var d: Vector2 = a.pos - p.pos
		var need := r + 3.0
		if d.length() >= need:
			continue
		var n := d.normalized() if d.length() > 0.01 else Vector2.DOWN
		var np: Vector2 = (p.pos + n * need).clamp(ARENA.position, ARENA.end)
		if not _blocked(np):
			a.pos = np


func _set_state(a: Actor, s: String) -> void:
	if a.state != s:
		a.state = s
		a.t = 0.0


func _alive_enemies() -> Array:
	return actors.filter(func(x: Actor) -> bool: return x != hero and x.state != "dead")


func _separate() -> void:
	for i in actors.size():
		var a: Actor = actors[i]
		if a.state == "dead":
			continue
		for j in range(i + 1, actors.size()):
			var b: Actor = actors[j]
			if b.state == "dead":
				continue
			var d := b.pos - a.pos
			var need := a.radius + b.radius
			if d.length() < need and d.length() > 0.001:
				var push := d.normalized() * (need - d.length()) * 0.5
				a.pos -= push
				b.pos += push


func revive_hero() -> void:
	hero.hp = hero.max_hp
	hero.dead_t = 0.0
	_set_state(hero, "idle")
	events.append({"type": "respawn", "pos": hero.pos, "dir": Vector2.DOWN, "power": 0.5})


## Forget enemies that died long ago (their remains are presentation; the scene decides when to clear them).
func remove_dead() -> Array:
	var gone: Array = []
	for a in actors:
		if a != hero and a.state == "dead":
			gone.append(a.id)
	actors = actors.filter(func(x: Actor) -> bool: return x == hero or x.state != "dead")
	return gone


func alive_enemy_count() -> int:
	return _alive_enemies().size()
