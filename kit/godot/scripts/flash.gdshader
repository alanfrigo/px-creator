// Sprite flash in STEPS, never a fade: amount 1 = every pixel takes flash_color, 0.55 = a checkerboard of it, 0 = off.
// The SubViewport renders at native resolution, so FRAGCOORD counts ART pixels and the checker stays 1 px.
// No mix(): a blend would invent colours that are not in the palette.
shader_type canvas_item;
uniform float amount = 0.0;
uniform vec4 flash_color : source_color = vec4(1.0);

void fragment() {
	vec4 c = texture(TEXTURE, UV);
	bool on = amount >= 0.99 || (amount > 0.0 && mod(floor(FRAGCOORD.x) + floor(FRAGCOORD.y), 2.0) < 0.5);
	COLOR = vec4(on ? flash_color.rgb : c.rgb, c.a);
}
