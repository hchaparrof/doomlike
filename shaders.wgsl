struct Uniforms {
    size: vec2f, pos: vec2f,
    angle: f32, half_tan: f32, count: u32, grid: f32,
    portal: vec2f, time: f32, effects: u32,
}
struct Wall { seg: vec4f, color: vec4f, info: vec4f }     // color.a = sombra por orientación

@group(0) @binding(0) var<uniform> u: Uniforms;
@group(0) @binding(1) var<storage, read> walls: array<Wall>;

fn ray_for(column: f32) -> vec2f {
    let x = column / u.size.x * 2.0 - 1.0;
    let forward = vec2f(cos(u.angle), sin(u.angle));
    return forward + vec2f(-forward.y, forward.x) * x * u.half_tan;
}

// ---------- compute: un rayo por columna ----------
@group(0) @binding(2) var<storage, read_write> hits_out: array<vec2f>;

fn cross2(a: vec2f, b: vec2f) -> f32 { return a.x * b.y - a.y * b.x; }

@compute @workgroup_size(64)
fn trace(@builtin(global_invocation_id) id: vec3u) {
    if (f32(id.x) >= u.size.x) { return; }
    let ray = ray_for(f32(id.x) + 0.5);
    var best = 1e9;
    var hit = -1.0;
    for (var i = 0u; i < u.count; i++) {
        let s = walls[i].seg;
        let edge = s.zw - s.xy;
        let w = s.xy - u.pos;
        let den = cross2(ray, edge);
        if (abs(den) < 1e-7) { continue; }
        let t = cross2(w, edge) / den;
        let k = cross2(w, ray) / den;
        if (t > 1e-4 && t < best && k >= 0.0 && k <= 1.0) { best = t; hit = f32(i); }
    }
    hits_out[id.x] = vec2f(best, hit);
}

// ---------- dibujo ----------
@group(0) @binding(3) var<storage, read> hits: array<vec2f>;
@group(0) @binding(4) var zones: texture_2d<f32>;
@group(0) @binding(5) var tint: texture_2d<f32>;
@group(0) @binding(6) var detail: texture_2d_array<f32>;
@group(0) @binding(7) var soft: sampler;
@group(0) @binding(8) var sharp: sampler;
@group(0) @binding(9) var overlay: texture_2d<f32>;

@vertex
fn vertex(@builtin(vertex_index) i: u32) -> @builtin(position) vec4f {
    // Un solo triángulo que cubre toda la pantalla
    return vec4f(f32((i << 1u) & 2u) * 2.0 - 1.0, f32(i & 2u) * 2.0 - 1.0, 0.0, 1.0);
}

fn scene(pixel: vec2f) -> vec3f {
    let focal = u.size.x * 0.5 / u.half_tan;
    let y = pixel.y - u.size.y * 0.5;                  // positivo bajo el horizonte
    let h = hits[u32(pixel.x)];
    if (h.y >= 0.0 && abs(y) < focal / h.x * 0.5) {
        let wall = walls[u32(h.y)];
        let hit_at = u.pos + h.x * ray_for(pixel.x);
        let p3 = vec3f(hit_at, 0.5 - y * h.x / focal);
        var s = Surface(wall.color.rgb, 0.0);               // sin material: color liso
        if (wall.info.x >= 0.0) {
            var along = dot(hit_at, normalize(wall.seg.zw - wall.seg.xy));
            if (wall.info.y > 0.5) { along = distance(hit_at, wall.seg.zw); }  // puerta
            let r = ray_for(pixel.x);
            let T = normalize(wall.seg.zw - wall.seg.xy);
            var shift = vec2f(dot(r, T), y / focal) / max(abs(cross2(r, T)), 0.2);
            if (wall.info.y > 0.5) { shift.x = -shift.x; }      // puerta
            let uv2 = parallax(i32(wall.info.x), vec2f(along, 1.0 - p3.z), shift);
            s = material(i32(wall.info.x), uv2, wall.color.rgb,
                max(0.0, log2(h.x * 64.0 / focal)));
        }
        let lit = s.color * wall.color.a / (1.0 + h.x * 0.12);
        return mix(apply_effects(lit, p3, h.x), s.color, s.glow);
    }
    let d = focal * 0.5 / max(abs(y), 0.5);
    let p = u.pos + d * ray_for(pixel.x);
    let cells = vec2i(textureDimensions(zones));
    let cell = clamp(vec2i(floor(p * u.grid)), vec2i(0), cells - 1);
    let ids = textureLoad(zones, cell, 0).rg * 255.0;  // r = piso, g = techo
    let layer = i32(round(select(ids.g, ids.r, y > 0.0)));
    let lod = max(0.0, log2(d * 64.0 / focal));
    var uv = clamp(p * u.grid / vec2f(cells), vec2f(0.0), vec2f(1.0));
    uv.y = uv.y * 0.5 + select(0.5, 0.0, y > 0.0);     // piso arriba, techo abajo
    let uv2 = parallax(layer, p, ray_for(pixel.x) / max(abs(y) / focal, 0.2));
    let s = material(layer, uv2, textureSampleLevel(tint, soft, uv, 0.0).rgb, lod);
    let lit = s.color / (1.0 + d * 0.12);
    return mix(apply_effects(lit, vec3f(p, select(1.0, 0.0, y > 0.0)), d), s.color, s.glow);
}

@fragment
fn fragment(@builtin(position) pos: vec4f) -> @location(0) vec4f {
    var color = draw_sprites(pos.xy, scene(pos.xy));
    let corner = vec2i(pos.xy);
    if (all(corner < vec2i(textureDimensions(overlay)))) {
        let o = textureLoad(overlay, corner, 0);
        color = mix(color, o.rgb, o.a);
    }
    return vec4f(color, 1.0);
}
