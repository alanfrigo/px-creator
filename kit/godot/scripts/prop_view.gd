## Draws one scenery prop from the rules' state: standing (damage stage), falling (sheared frames, mirrored to fall
## left), fallen (stump + log), broken (rubble) or gone. The node sits on the prop's BASE, so y-sort is by base.
extends Node2D

const KD = preload("res://scripts/kit_data.gd")

const FALL_TIME := 0.9           # must match sim.gd
const FALL_W := 80               # tree_fall cell: 6 tipping frames, then lying (6), crown thinned (7), bare log (8)
const FALL_PIVOT := 24           # x of the trunk's base inside that cell
const FALL_FRAMES := 6
const CROWN_STAYS := 1.3         # seconds the foliage lies there before it thins out
const CROWN_THIN := 0.25

var prop                         # sim.gd Prop
var def: Dictionary
var mat: ShaderMaterial
var fade := false
var hit_age := 99.0
var _seq := 0


func setup(p, shader: Shader) -> void:
	prop = p
	def = p.def
	mat = ShaderMaterial.new()
	mat.shader = shader
	material = mat
	position = p.pos.round()
	mat.set_shader_parameter("phase", fmod(p.pos.x * 0.131 + p.pos.y * 0.071, TAU))
	mat.set_shader_parameter("flash_color", KD.color("glint"))


func advance(dt: float) -> void:
	if prop.hit_seq != _seq:
		_seq = prop.hit_seq
		hit_age = 0.0
	hit_age += dt
	# props are BIG: a full white silhouette of a 32x48 tree reads as a blob, so they get the checkerboard step only
	var amount := 0.55 if hit_age < 0.06 else 0.0
	mat.set_shader_parameter("amount", amount)
	var standing: bool = prop.state == "standing"
	var cw := 32 if def["sheet"] == "tree" else (24 if def["sheet"] == "boulder" else 16)
	var ch := 48 if def["sheet"] == "tree" else (24 if def["sheet"] == "boulder" else 16)
	mat.set_shader_parameter("cell", Vector4(prop.stage() * cw if def["sheet"] != "bush" else int(def.get("col", 0)) * cw,
		int(def.get("row", 0)) * ch, cw, ch))
	var crown := 0.0
	if def["sheet"] == "tree":
		crown = 30.0 if def["id"] == "tree_round" else 36.0
	mat.set_shader_parameter("crown_rows", crown if standing else 0.0)
	mat.set_shader_parameter("sway", float(def.get("sway", 0)) if standing else 0.0)
	mat.set_shader_parameter("fade", 1.0 if fade and standing else 0.0)
	scale.x = -1.0 if prop.state in ["falling", "fallen"] and prop.fall_dir < 0 else 1.0     # exact mirror, never a rotation
	# the foliage pile is tall, so it stays y-sorted; the bare log and the rubble are flat on the ground
	z_index = -4 if prop.state == "broken" or (prop.state == "fallen" and prop.t > CROWN_STAYS + CROWN_THIN) else 0
	queue_redraw()


func _draw() -> void:
	var shake := 0.0
	if hit_age < 0.12:
		shake = 1.0 if int(hit_age * 30.0) % 2 == 0 else -1.0     # 1 px body shake, whole pixels
	var sheet: String = def["sheet"]
	match String(prop.state):
		"standing":
			var cw := 32 if sheet == "tree" else (24 if sheet == "boulder" else 16)
			var ch := 48 if sheet == "tree" else (24 if sheet == "boulder" else 16)
			var col: int = int(def.get("col", 0)) if sheet == "bush" else prop.stage()
			var row: int = int(def.get("row", 0))
			draw_texture_rect_region(KD.tex("world/%s.png" % sheet), Rect2(Vector2(-cw / 2 + shake, -(ch - 2)), Vector2(cw, ch)),
				Rect2(col * cw, row * ch, cw, ch))
		"falling":
			var t: float = clampf(prop.t / FALL_TIME, 0.0, 0.999)
			var f := mini(FALL_FRAMES - 1, int(pow(t, 1.5) * FALL_FRAMES))     # the fall accelerates
			_fall_cell(f)                                           # every frame already includes the stump
		"fallen":
			_fall_cell(FALL_FRAMES if prop.t < CROWN_STAYS else (FALL_FRAMES + 1 if prop.t < CROWN_STAYS + CROWN_THIN else FALL_FRAMES + 2))
		"broken":
			if def.has("rubble"):
				draw_texture_rect_region(KD.tex("world/rubble.png"), Rect2(Vector2(-8, -14), Vector2(16, 16)),
					Rect2(int(def["rubble"]) * 16, 0, 16, 16))


func _fall_cell(f: int) -> void:
	draw_texture_rect_region(KD.tex("world/tree_fall.png"), Rect2(Vector2(-FALL_PIVOT, -46), Vector2(FALL_W, 48)),
		Rect2(f * FALL_W, int(def.get("row", 0)) * 48, FALL_W, 48))
