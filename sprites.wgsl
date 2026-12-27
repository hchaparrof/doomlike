// Sprites: láminas que siempre miran a la cámara.
struct Sprite { pos: vec2f, size: vec2f, layer: f32, glow: f32, z: f32, pad: f32 }

@group(0) @binding(10) var<storage, read> sprite_list: array<Sprite>;
@group(0) @binding(11) var sprite_images: texture_2d_array<f32>;

fn draw_sprites(pixel: vec2f, behind: vec3f) -> vec3f {
    let focal = u.size.x * 0.5 / u.half_tan;
    let x = pixel.x / u.size.x * 2.0 - 1.0;
    let y = pixel.y - u.size.y * 0.5;
    let forward = vec2f(cos(u.angle), sin(u.angle));
    let right = vec2f(-forward.y, forward.x);
    let wall_depth = prof;    // la pared opaca tapa lo que esté detrás    // la pared tapa lo que esté detrás
    var color = behind;
    for (var i = 0u; i < arrayLength(&sprite_list); i++) {
        let s = sprite_list[i];
        let rel = s.pos - u.pos;
        let depth = dot(rel, forward);
        let marcado = s.glow > 1.5;
        let tapado = depth >= wall_depth;
        if (depth < 0.1 || (tapado && !marcado) || s.size.y <= 0.0) { continue; }
        let across = (depth * x * u.half_tan - dot(rel, right)) / s.size.x + 0.5;
        let z = 0.5 - y * depth / focal;
        let up = (z - s.z) / s.size.y;
        if (across < 0.0 || across >= 1.0 || up < 0.0 || up >= 1.0) { continue; }
        let cells = vec2f(textureDimensions(sprite_images));
        let texel = textureLoad(sprite_images, vec2i(vec2f(across, 1.0 - up) * cells),
                                i32(s.layer), 0);
        if (texel.a <= 0.0) { continue; }
        if (tapado) {                       // silueta plana sobre la pared
           color = mix(color, vec3f(1.0, 0.35, 0.15), 0.6);
            continue;
        }
        let p3 = vec3f(u.pos + depth * ray_for(pixel.x), z);
        let lit = apply_effects(texel.rgb / (1.0 + depth * 0.12), p3, depth);
        // Llegan del más lejano al más cercano: cada uno se mezcla encima
        color = mix(color, mix(lit, texel.rgb, min(s.glow, 1.0)), texel.a);
    }
    return color;
}
