## The arena's layout, made from a seed (same seed = same arena): walls, a pond (shallow + deep), a dirt path,
## props and decor. It also composes the static ground into ONE image: ground tiles by hash, lighter patches,
## dual-grid dirt and bank (a corner piece where four tiles meet), and the 47-tile wall.
## Method: references/cenario-e-props.md. Art: pxkit/world.py (built into res://assets/world).
extends RefCounted

const KD = preload("res://scripts/kit_data.gd")

const T := 16
const W := 30                      # tiles
const H := 20
const CLEAR_CENTER := Vector2(15.0, 10.5)   # the middle stays open for fighting
const CLEAR_RADIUS := Vector2(6.5, 4.2)

var seed_value := 7
var walls: Dictionary = {}         # Vector2i -> true
var water: Dictionary = {}
var deep: Dictionary = {}
var dirt: Dictionary = {}
var props: Array = []              # [{id, pos}]
var decor: Array = []              # [{pos: Vector2i (top-left), kind: int, variant: int}]
var wall_lookup: Array = []


func _init(seed := 7) -> void:
	seed_value = seed
	wall_lookup = KD.json("assets/world/wall_blob.json")["lookup"]
	_layout()


# ------------------------------------------------------------------ deterministic hash
static func hash2(a: int, b: int, s: int = 0) -> int:
	var h := (a * 374761393 + b * 668265263 + s * 2246822519) & 0x7fffffff
	h = ((h ^ (h >> 13)) * 1274126177) & 0x7fffffff
	return (h ^ (h >> 16)) & 0x7fffffff


static func rnd(a: int, b: int, s: int = 0) -> float:
	return float(hash2(a, b, s) % 100000) / 100000.0


static func vnoise(fx: float, fy: float, s: int) -> float:
	var x0 := floori(fx)
	var y0 := floori(fy)
	var tx := smoothstep(0.0, 1.0, fx - x0)
	var ty := smoothstep(0.0, 1.0, fy - y0)
	var a := rnd(x0, y0, s)
	var b := rnd(x0 + 1, y0, s)
	var c := rnd(x0, y0 + 1, s)
	var d := rnd(x0 + 1, y0 + 1, s)
	return lerpf(lerpf(a, b, tx), lerpf(c, d, tx), ty)


# ------------------------------------------------------------------ layout (zones FIRST, then filling)
func _layout() -> void:
	for y in H:
		for x in W:
			if x < 2 or y < 2 or x >= W - 2 or y >= H - 2:
				walls[Vector2i(x, y)] = true
	# pond: a noisy ellipse; deep only where every neighbour is water (deep water in a small pond reads as a hard diamond)
	for y in range(10, 18):
		for x in range(18, 28):
			var e := pow((x - 22.5) / 3.8, 2) + pow((y - 14.0) / 2.6, 2) + (vnoise(x / 2.0, y / 2.0, seed_value) - 0.5) * 0.6
			if e < 1.0 and not walls.has(Vector2i(x, y)):
				water[Vector2i(x, y)] = true
	for t in water:
		var all_in := true
		for dy in range(-1, 2):
			for dx in range(-1, 2):
				if not water.has(t + Vector2i(dx, dy)):
					all_in = false
		if all_in:
			deep[t] = true
	# dirt path: a wobbly polyline, 1-2 tiles wide, ending under the walls
	var pts := [Vector2(1, 7), Vector2(8, 8.5), Vector2(13, 6), Vector2(19, 5.5), Vector2(29, 4)]
	for i in pts.size() - 1:
		var a: Vector2 = pts[i]
		var b: Vector2 = pts[i + 1]
		var n := int(a.distance_to(b) * 3)
		for k in n + 1:
			var p := a.lerp(b, float(k) / n)
			var width := 0.55 + vnoise(p.x / 3.0, p.y / 3.0, seed_value + 5) * 0.6
			for dy in range(-2, 3):
				for dx in range(-2, 3):
					var t := Vector2i(floori(p.x) + dx, floori(p.y) + dy)
					if Vector2(t.x + 0.5, t.y + 0.5).distance_to(p) < width + 0.5 and not water.has(t):
						dirt[t] = true
	_place_props()
	_place_decor()


func _free_tile(t: Vector2i, margin: int) -> bool:
	for dy in range(-margin, margin + 1):
		for dx in range(-margin, margin + 1):
			var n := t + Vector2i(dx, dy)
			if water.has(n) or dirt.has(n):
				return false
	return not walls.has(t)


func _place_props() -> void:
	for y in range(2, H - 2):
		for x in range(2, W - 2):
			var t := Vector2i(x, y)
			var c := Vector2(x + 0.5, y + 0.5)
			var clear := pow((c.x - CLEAR_CENTER.x) / CLEAR_RADIUS.x, 2) + pow((c.y - CLEAR_CENTER.y) / CLEAR_RADIUS.y, 2)
			if clear < 1.0 or not _free_tile(t, 1 if y > 2 else 0):
				continue
			var r := rnd(x, y, seed_value + 11)
			var edge := clampf(clear - 1.0, 0.0, 1.5) / 1.5       # denser toward the walls
			var id := ""
			if r < 0.10 + 0.22 * edge:
				id = "tree_round" if rnd(x, y, seed_value + 12) < 0.55 else "tree_conifer"
			elif r < 0.13 + 0.22 * edge:
				id = "boulder" if rnd(x, y, seed_value + 13) < 0.5 else "boulder_small"
			elif r < 0.17 + 0.22 * edge:
				id = "bush_berries" if rnd(x, y, seed_value + 14) < 0.3 else "bush"
			if id == "":
				continue
			var pos := Vector2(x * T + 8 + (rnd(x, y, 21) - 0.5) * 8, y * T + 12 + (rnd(x, y, 22) - 0.5) * 6).round()
			var spacing := 26.0 if id.begins_with("tree") else 18.0
			var ok := true
			for p in props:
				if pos.distance_to(p["pos"]) < spacing:
					ok = false
					break
			if ok:
				props.append({"id": id, "pos": pos})


func _place_decor() -> void:
	for y in range(2, H - 2):
		for x in range(2, W - 2):
			var t := Vector2i(x, y)
			if not _free_tile(t, 0) or rnd(x, y, seed_value + 31) > 0.30:
				continue
			var pos := Vector2i(x * T, y * T)
			var near := false
			for p in props:
				if Vector2(pos + Vector2i(8, 12)).distance_to(p["pos"]) < 12.0:
					near = true
					break
			if near:
				continue
			var k := rnd(x, y, seed_value + 32)
			var kind := 0 if k < 0.45 else (1 if k < 0.65 else (2 if k < 0.85 else 3))   # tuft, flower, pebbles, twig
			decor.append({"pos": pos, "kind": kind, "variant": hash2(x, y, 33) % 4})


# ------------------------------------------------------------------ queries used by the rules and the scene
func tile_of(p: Vector2) -> Vector2i:
	return Vector2i(floori(p.x / T), floori(p.y / T))


func is_deep_at(p: Vector2) -> bool:
	return deep.has(tile_of(p))


func is_water_at(p: Vector2) -> bool:
	return water.has(tile_of(p))


func is_dirt_at(p: Vector2) -> bool:
	return dirt.has(tile_of(p))


## Corner (cx, cy) sits where tiles (cx-1, cy-1), (cx, cy-1), (cx-1, cy), (cx, cy) meet: bits 1 TL, 2 TR, 4 BL, 8 BR.
static func corner_bits(tiles: Dictionary, cx: int, cy: int) -> int:
	return int(tiles.has(Vector2i(cx - 1, cy - 1))) | int(tiles.has(Vector2i(cx, cy - 1))) << 1 \
		| int(tiles.has(Vector2i(cx - 1, cy))) << 2 | int(tiles.has(Vector2i(cx, cy))) << 3


## Every non-empty corner of a tile set: [Vector2i corner, bits].
func corners_of(tiles: Dictionary) -> Array:
	var out: Array = []
	for cy in H + 1:
		for cx in W + 1:
			var b := corner_bits(tiles, cx, cy)
			if b != 0:
				out.append([Vector2i(cx, cy), b])
	return out


func wall_mask(t: Vector2i) -> int:
	var m := 0
	var dirs := [[1, Vector2i(0, -1)], [2, Vector2i(1, -1)], [4, Vector2i(1, 0)], [8, Vector2i(1, 1)],
		[16, Vector2i(0, 1)], [32, Vector2i(-1, 1)], [64, Vector2i(-1, 0)], [128, Vector2i(-1, -1)]]
	for d in dirs:
		var n: Vector2i = t + d[1]
		if walls.has(n) or n.x < 0 or n.y < 0 or n.x >= W or n.y >= H:     # outside the map counts as wall
			m |= d[0]
	return m


# ------------------------------------------------------------------ static ground image
func ground_image() -> Image:
	var img := Image.create(W * T, H * T, false, Image.FORMAT_RGBA8)
	var tiles := _sheet("ground")
	for y in H:
		for x in W:
			var r := rnd(x, y, seed_value + 41)
			var i := (5 + hash2(x, y, 42) % 3) if r < 0.10 else hash2(x, y, 43) % 5     # detail tiles are rare
			img.blit_rect(tiles, Rect2i(i * T, 0, T, T), Vector2i(x * T, y * T))
	_patches(img)
	var dirt_sheet := _sheet("dirt")
	for c in corners_of(dirt):
		var variant := hash2(c[0].x, c[0].y, 44) % 2
		img.blend_rect(dirt_sheet, Rect2i(c[1] * T, variant * T, T, T), c[0] * T - Vector2i(8, 8))
	var bank := _sheet("bank")
	for c in corners_of(water):
		img.blend_rect(bank, Rect2i(c[1] * T, 0, T, T), c[0] * T - Vector2i(8, 8))
	var wall := _sheet("wall")
	for t in walls:
		var col: int = wall_lookup[wall_mask(t)]
		img.blit_rect(wall, Rect2i(col * T, 0, T, T), t * T)
	return img


## Rare lighter patches from slow value noise, with a checkerboard band at their edge instead of a blend.
## Only the base tone changes, so specks, details and the darkest tone (kept for contact shadows) stay.
func _patches(img: Image) -> void:
	var base := KD.color("leaf3")
	var hi := KD.color("leaf2")
	for y in img.get_height():
		for x in img.get_width():
			var n := vnoise(x / 28.0, y / 20.0, seed_value + 51) * 0.7 + vnoise(x / 9.0, y / 7.0, seed_value + 52) * 0.3
			if (n > 0.70 or (n > 0.67 and (x + y) % 2 == 0)) and img.get_pixel(x, y).is_equal_approx(base):
				img.set_pixel(x, y, hi)


static func _sheet(name: String) -> Image:
	return Image.load_from_file(ProjectSettings.globalize_path("res://assets/world/%s.png" % name))
