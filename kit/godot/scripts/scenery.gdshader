// Scenery props: wind sway, crown dissolve and hit flash, all in WHOLE PIXELS.
//  - sway: crown rows shift sideways by an integer number of pixels (more at the top, none at the trunk); each prop
//    has its own phase, so the forest never sways in sync. Never a rotation or a smooth bend.
//  - fade: when someone is behind the crown, its pixels drop out in a 1 px CHECKERBOARD (never alpha).
//  - flash: 0 / 0.55 (checkerboard) / 1, never a blend that invents colours.
shader_type canvas_item;

uniform vec4 cell = vec4(0.0, 0.0, 32.0, 48.0);   // the region being drawn, in texture pixels
uniform float crown_rows = 0.0;                   // rows from the top of the cell that sway and fade
uniform float sway = 0.0;                         // amplitude in px (0 = still)
uniform float phase = 0.0;
uniform float fade = 0.0;
uniform float amount = 0.0;
uniform vec4 flash_color : source_color = vec4(1.0);

void fragment() {
	vec2 texel = UV / TEXTURE_PIXEL_SIZE;
	float row = floor(texel.y - cell.y);
	vec4 c = texture(TEXTURE, UV);
	if (sway > 0.0 && row < crown_rows) {
		float gust = sin(TIME * 1.7 + phase) * 0.6 + sin(TIME * 0.53 + phase * 0.31) * 0.4;
		float weight = 1.0 - row / crown_rows;
		float shift = floor(sway * gust * weight + 0.5);
		float sx = texel.x - shift;
		c = (sx < cell.x || sx >= cell.x + cell.z) ? vec4(0.0) : texture(TEXTURE, vec2(sx, texel.y) * TEXTURE_PIXEL_SIZE);
	}
	bool checker = mod(floor(texel.x) + floor(texel.y), 2.0) < 0.5;   // tied to the sprite, so it never crawls when the camera moves
	if (fade > 0.5 && row < crown_rows && checker) {
		c.a = 0.0;
	}
	bool on = amount >= 0.99 || (amount > 0.0 && checker);
	COLOR = vec4(on ? flash_color.rgb : c.rgb, c.a);
}
