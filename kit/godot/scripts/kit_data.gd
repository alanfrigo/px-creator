## Reads what the Python kit builds: res://data/*.json and res://assets/**/*.png.
## PNGs are loaded straight from disk as images, so no import step (and no import filter) can touch them.
extends RefCounted

static var _json: Dictionary = {}
static var _tex: Dictionary = {}
static var _pal: Dictionary = {}


static func json(path: String) -> Variant:
	if not _json.has(path):
		var f := FileAccess.open("res://" + path, FileAccess.READ)
		if f == null:
			push_error("missing res://%s (run the kit build first)" % path)
			return {}
		_json[path] = JSON.parse_string(f.get_as_text())
	return _json[path]


static func tex(path: String) -> Texture2D:
	if not _tex.has(path):
		var img := Image.load_from_file(ProjectSettings.globalize_path("res://assets/" + path))
		if img == null:
			push_error("missing res://assets/" + path)
			return null
		_tex[path] = ImageTexture.create_from_image(img)
	return _tex[path]


static func color(name: String) -> Color:
	if _pal.is_empty():
		var colors: Dictionary = json("data/palette.json")["colors"]
		for k in colors:
			_pal[k] = Color(String(colors[k]))
	if not _pal.has(name):
		push_error("colour not in palette: " + name)
		return Color.MAGENTA
	return _pal[name]


static func list_by_id(path: String, key: String) -> Dictionary:
	var out: Dictionary = {}
	for rec in json(path)[key]:
		out[rec["id"]] = rec
	return out


## Compass index N,NE,E,SE,S,SW,W,NW of a direction (the row/column order of every 8-orientation sheet).
static func orient8(d: Vector2) -> int:
	if d == Vector2.ZERO:
		return 4
	return posmod(int(round(atan2(d.x, -d.y) / (PI / 4.0))), 8)


## Facing name used by character sheets (S, N, W, E).
static func dir4(d: Vector2) -> String:
	if absf(d.x) > absf(d.y):
		return "E" if d.x > 0.0 else "W"
	return "S" if d.y >= 0.0 else "N"
