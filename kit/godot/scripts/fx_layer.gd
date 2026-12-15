## One draw layer of effects (ground, world or top): sprite-sheet effects first, then pixel particles.
## Port of pxkit/particles.py: every particle is a 1-3 px square at floor(x), floor(y - z); colour by life STAGE
## (never interpolated); dissolve is a checkerboard that flips every 2 frames (never alpha).
extends Node2D

const KD = preload("res://scripts/kit_data.gd")

const GROUND_Y := 0.8      # vy foreshortening of the ground plane
const GROUND_OY := 0.7     # vertical radius of rings and areas
const MAX_ITEMS := 2500


class P:
	var x := 0.0
	var y := 0.0
	var z := 0.0
	var vx := 0.0
	var vy := 0.0
	var vz := 0.0
	var life := 0.3
	var age := 0.0
	var colors: Array = []
	var size0 := 1
	var size1 := 1
	var gravity := 0.0
	var drag := 0.0
	var bounce := 0.0
	var flicker := 0.0
	var dissolve := true
	var resting := false


var items: Array = []
var sprites: Array = []          # {tex, cw, ch, cols, row, x, y, t, fps, loop, hold}
var dropped := 0
var frame := 0
var rng := RandomNumberGenerator.new()


func emit(pr: Dictionary, x: float, y: float, dir: Vector2, power: float, n: float) -> void:
	var count := int(round(rng.randi_range(int(pr.get("count_min", 4)), int(pr.get("count_max", 8))) * (0.6 + 0.8 * power) * n))
	var spd_k := 0.85 + 0.3 * power
	var has_dir := dir != Vector2.ZERO
	var base: float = dir.angle() if has_dir else [0.0, 2.0944, 4.18879][rng.randi_range(0, 2)]   # no direction: one of 3 cones
	var shape: String = pr.get("shape", "cone")
	var spread := deg_to_rad(float(pr.get("spread", 60)))
	var r: float = pr.get("radius", 0.0)
	var cols: Array = []
	for c in pr["colors"]:
		cols.append(KD.color(c))
	for i in count:
		if items.size() >= MAX_ITEMS:
			dropped += 1
			continue
		var ang: float = base + rng.randf_range(-spread / 2.0, spread / 2.0)
		var ox := 0.0
		var oy := 0.0
		if shape == "ring":
			var a := rng.randf_range(0.0, TAU)
			ox = cos(a) * r
			oy = sin(a) * r * GROUND_OY
			ang = a
		elif shape == "area":
			var a2 := rng.randf_range(0.0, TAU)
			var rr := r * sqrt(rng.randf())
			ox = cos(a2) * rr
			oy = sin(a2) * rr * GROUND_OY
			ang = rng.randf_range(0.0, TAU)
		elif shape == "line":
			var t := rng.randf_range(0.0, float(pr.get("along", 8)))
			var ba: float = base if has_dir else 0.0
			ox = cos(ba) * t
			oy = sin(ba) * t
		elif shape == "point" and not has_dir:
			ang = rng.randf_range(0.0, TAU)
		var sp := rng.randf_range(float(pr.get("speed_min", 20)), float(pr.get("speed_max", 60))) * spd_k
		var p := P.new()
		p.x = x + ox
		p.y = y + oy
		p.z = pr.get("z0", 0.0)
		p.vx = cos(ang) * sp
		p.vy = sin(ang) * sp * GROUND_Y
		p.vz = rng.randf_range(float(pr.get("up_min", 0)), float(pr.get("up_max", 0)))
		p.life = rng.randf_range(float(pr.get("life_min", 0.3)), float(pr.get("life_max", 0.6)))
		p.colors = cols
		p.size0 = int(pr.get("size0", 1))
		p.size1 = int(pr.get("size1", 1))
		p.gravity = pr.get("gravity", 0.0)
		p.drag = pr.get("drag", 0.0)
		p.bounce = pr.get("bounce", 0.0)
		p.flicker = pr.get("flicker", 0.0)
		p.dissolve = pr.get("dissolve", true)
		items.append(p)


func add_sprite(tex: Texture2D, cw: int, ch: int, row: int, x: float, y: float, fps: float, loop: bool, hold: bool) -> void:
	sprites.append({"tex": tex, "cw": cw, "ch": ch, "cols": tex.get_width() / cw, "row": row, "x": x, "y": y,
		"t": 0.0, "fps": fps, "loop": loop, "hold": hold})


## Explicit step, not tied to the frame callback: pause, slow motion and frame-step only scale dt.
func step(dt: float) -> void:
	frame += 1
	var keep: Array = []
	for p in items:
		p.age += dt
		if p.age >= p.life:
			continue
		if not p.resting:
			var k := maxf(0.0, 1.0 - p.drag * dt)
			p.vx *= k
			p.vy *= k
			p.vz -= p.gravity * dt        # positive gravity falls, NEGATIVE rises (smoke, dust)
			p.x += p.vx * dt
			p.y += p.vy * dt
			p.z += p.vz * dt
			if p.z <= 0.0:
				p.z = 0.0
				if p.gravity > 0.0:
					if p.bounce > 0.0 and absf(p.vz) > 12.0:
						p.vz = -p.vz * p.bounce
						p.vx *= 0.7
						p.vy *= 0.7
					else:
						p.resting = true     # settles on the ground until its life ends
						p.vx = 0.0
						p.vy = 0.0
						p.vz = 0.0
		keep.append(p)
	items = keep
	var alive: Array = []
	for s in sprites:
		s["t"] += dt
		var n := int(s["t"] * s["fps"])
		if n >= s["cols"] and not s["loop"] and not s["hold"]:
			continue
		alive.append(s)
	sprites = alive
	queue_redraw()


func _draw() -> void:
	for s in sprites:
		var cw: int = s["cw"]
		var ch: int = s["ch"]
		var n := int(s["t"] * s["fps"])
		var col: int = (n % s["cols"]) if s["loop"] else mini(n, s["cols"] - 1)
		var at := Vector2(floorf(s["x"] - cw / 2.0), floorf(s["y"] - ch / 2.0))
		draw_texture_rect_region(s["tex"], Rect2(at, Vector2(cw, ch)), Rect2(col * cw, s["row"] * ch, cw, ch))
	var flick := RandomNumberGenerator.new()
	flick.seed = frame * 7919          # flicker must not disturb the emit stream
	for p in items:
		var ratio: float = p.age / p.life
		var ncol: int = p.colors.size()
		var stage := mini(ncol - 1, int(ratio * ncol))
		var size: int = p.size0 if ratio < 0.55 else p.size1
		var x := floori(p.x)
		var y := floori(p.y - p.z)
		if p.flicker > 0.0 and flick.randf() < p.flicker:
			continue
		var c: Color = p.colors[stage]
		if p.dissolve and ratio > 0.8:
			for dy in size:
				for dx in size:
					if (x + dx + y + dy + frame / 2) % 2 != 0:
						draw_rect(Rect2(x + dx, y + dy, 1, 1), c)
		else:
			draw_rect(Rect2(x, y, size, size), c)
