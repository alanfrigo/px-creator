## Native-resolution HUD, drawn pixel by pixel: health in segments, the 5 weapon slots with their key number.
## No engine font: at 320x180 a vector font would be blurred or scaled, so digits are a 3x5 bitmap in code.
extends Node2D

const KD = preload("res://scripts/kit_data.gd")

const DIGITS := {
	"1": ["010", "110", "010", "010", "111"], "2": ["110", "001", "010", "100", "111"],
	"3": ["110", "001", "010", "001", "110"], "4": ["101", "101", "111", "001", "001"],
	"5": ["111", "100", "110", "001", "110"], "6": ["011", "100", "110", "101", "010"],
	"7": ["111", "001", "010", "010", "010"], "8": ["010", "101", "010", "101", "010"],
	"9": ["010", "101", "011", "001", "110"], "0": ["010", "101", "101", "101", "010"],
}

var hp := 1.0
var max_hp := 1.0
var hurt_age := 99.0
var weapon_ids: Array = []
var selected := 0
var weapons: Dictionary = {}
var wave := 0


func _draw() -> void:
	var ink := KD.color("ink")
	# health: 12 segments, 3 px wide, a 1 px ink frame; it blinks white for 2 frames when hit
	var segs := 12
	var filled := int(ceil(hp / max_hp * segs)) if hp > 0.0 else 0
	draw_rect(Rect2(4, 4, segs * 4 + 1, 6), ink)
	for i in segs:
		var c := KD.color("blood1") if i < filled else KD.color("night")
		if i < filled and hurt_age < 0.06:
			c = KD.color("glint")
		draw_rect(Rect2(5 + i * 4, 5, 3, 4), c)
		if i < filled:
			draw_rect(Rect2(5 + i * 4, 5, 3, 1), KD.color("amber1") if hurt_age >= 0.06 else KD.color("glint"))
	# wave number
	_digits(str(wave), Vector2(segs * 4 + 9, 5), KD.color("bone1"))
	# weapon slots: 20x20, the selected one framed in amber
	var n := weapon_ids.size()
	var x0 := 160 - (n * 22) / 2
	for i in n:
		var r := Rect2(x0 + i * 22, 156, 20, 20)
		draw_rect(r, ink)
		draw_rect(r.grow(-1), KD.color("slate"))
		if i == selected:
			draw_rect(r, KD.color("amber2"), false, 1.0)
		var w: Dictionary = weapons[weapon_ids[i]]
		# NE orientation of the 32x32 weapon cell, cropped to the 18x18 around the grip
		draw_texture_rect_region(KD.tex("weapons/%s.png" % w["sprite"]), Rect2(r.position + Vector2(1, 1), Vector2(18, 18)),
			Rect2(1 * 32 + 12, 0, 18, 18))
		_digits(str(i + 1), r.position + Vector2(1, -6), KD.color("amber1") if i == selected else KD.color("stone2"))


func _digits(s: String, at: Vector2, c: Color) -> void:
	var x := at.x
	for ch in s:
		var g: Array = DIGITS[ch]
		for yy in 5:
			for xx in 3:
				if g[yy][xx] == "1":
					draw_rect(Rect2(x + xx, at.y + yy, 1, 1), c)
		x += 4
