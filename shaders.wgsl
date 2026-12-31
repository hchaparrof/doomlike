struct Uniforms {
    size: vec2f, pos: vec2f,
    angle: f32, half_tan: f32, count: u32, grid: f32,
    portal: vec2f, time: f32, effects: u32,
    agua: f32, ojo: f32, r1: f32, r2: f32,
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
const CAPAS = 4u;      // paredes que recuerda cada columna

fn cross2(a: vec2f, b: vec2f) -> f32 { return a.x * b.y - a.y * b.x; }

@compute @workgroup_size(64)
fn trace(@builtin(global_invocation_id) id: vec3u) {
    if (f32(id.x) >= u.size.x) { return; }
    let ray = ray_for(f32(id.x) + 0.5);
    var best: array<vec2f, 4>;     // de cerca a lejos: (distancia, pared)
    for (var k = 0u; k < CAPAS; k++) { best[k] = vec2f(1e9, -1.0); }
    for (var i = 0u; i < u.count; i++) {
        if (walls[i].info.z > 1.5) { continue; }
        let s = walls[i].seg;
        let edge = s.zw - s.xy;
        let w = s.xy - u.pos;
        let den = cross2(ray, edge);
        if (den < 1e-7) { continue; }                 // caras traseras fuera
        let t = cross2(w, edge) / den;
        let k = cross2(w, ray) / den;
        if (t <= 1e-4 || t >= best[CAPAS - 1u].x || k < 0.0 || k > 1.0) { continue; }
        var j = CAPAS - 1u;                           // inserción ordenada
        while (j > 0u && best[j - 1u].x > t) { best[j] = best[j - 1u]; j--; }
        best[j] = vec2f(t, f32(i));
    }
    for (var k = 0u; k < CAPAS; k++) { hits_out[id.x * CAPAS + k] = best[k]; }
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
const CIELO = 5;

fn cielo(ray: vec2f, subida: f32) -> vec3f {
    let az = atan2(ray.y, ray.x);
    let h = atan(subida / length(ray));          // 0 = horizonte
    let base = mix(vec3f(0.85, 0.75, 0.65), vec3f(0.20, 0.42, 0.72), clamp(h * 2.2, 0.0, 1.0));
    let n = sin(az * 3.0 + u.time * 0.03 + sin(h * 9.0)) * sin(h * 23.0 + sin(az * 5.0));
    return mix(base, vec3f(1.0, 0.95, 0.9), smoothstep(0.2, 0.9, n) * 0.6);
}
const ABISMO = 6;  
fn abismo(ray: vec2f, d: f32) -> vec3f {
    for (var i = 1; i <= 24; i++) {
        let hondo = f32(i) * 0.06;                    // metros bajo el piso
        let q = u.pos + d * (1.0 + hondo / u.ojo) * ray;
        let luz = exp(-hondo * 1.6);
        let c = clamp(vec2i(floor(q * u.grid)), vec2i(0), vec2i(textureDimensions(zones)) - 1);
        if (i32(round(textureLoad(zones, c, 0).r * 255.0)) != ABISMO) {   // pared del foso
            return vec3f(0.30, 0.24, 0.22) * luz * (0.8 + 0.2 * sin(hondo * 40.0));
        }
        let celda = floor(q * 2.5);
        let azar = fract(sin(dot(celda, vec2f(12.9898, 78.233))) * 43758.5453);
        if (length(fract(q * 2.5) - 0.5) < (hondo - 0.25 - azar * 0.5) * 0.7) {
            return vec3f(0.75, 0.70, 0.60) * luz;     // pincho
        }
    }
    return vec3f(0.01, 0.02, 0.04);
}
var<private> prof: f32 = 1e9;    // profundidad de la pared opaca (para los sprites)

// Dónde está calado el coral. along: metros a lo largo de la pared, z: altura 0..1
fn hueco(along: f32, z: f32) -> bool {
    let v = sin(along * 23.0 + sin(z * 17.0) * 2.0) * sin(z * 29.0 + sin(along * 13.0) * 2.0);
    return v > 0.2 && z > 0.1 && z < 0.9;            // marco macizo arriba y abajo
}

fn scene(pixel: vec2f) -> vec3f {
    let focal = u.size.x * 0.5 / u.half_tan;
    let y = pixel.y - u.size.y * 0.5;                  // positivo bajo el horizonte
    for (var capa = 0u; capa < CAPAS; capa++) {
        let h = hits[u32(pixel.x) * CAPAS + capa];
        if (h.y < 0.0) { break; }
        let z = u.ojo - y * h.x / focal;
        if (z < 0.0 || z > 1.0) { break; }          // antes se llega al piso o al techo
        let wall = walls[u32(h.y)];
        let r = ray_for(pixel.x);
        let T = normalize(wall.seg.zw - wall.seg.xy);
        let hit_at = u.pos + h.x * r;
        var along = dot(hit_at, T);
        let fino = wall.info.x < -50.0;             // deja ver por detrás
        let macizo = wall.info.x < -1.5 && !fino;   // coral macizo
        let codigo = u32(max(-wall.info.x - 2.0, 0.0));
        var alto = wall.info.w;
        if (macizo && alto < 0.99) { alto += 0.035 * sin(along * 11.0) * sin(along * 4.3); }
        if (z > alto) {                             // pasa por encima
            if (y <= 0.0 || fino) { continue; }
            let t = (u.ojo - alto) * focal / y;       // ¿cae sobre la tapa?
            if (t <= h.x || t > h.x + min(0.2 / max(abs(cross2(r, T)), 0.05), 0.5)) { continue; }
            let q = u.pos + t * r;
            var c = wall.color.rgb;
            if (macizo) {
                c = coral_color(codigo % 4u, vec2f(dot(q, T), dot(q, vec2f(-T.y, T.x))), codigo / 4u);
            }
            prof = t;
            return apply_effects(c * 1.2 / (1.0 + t * 0.12), vec3f(q, alto), t);
        }
        let p3 = vec3f(hit_at, z);
        if (!fino && wall.info.z > 0.5 && hueco(along, z)) { continue; }     // se ve lo que hay detrás
        var s = Surface(wall.color.rgb, 0.0);       // sin material: color liso
        if (fino) {
            cal_mirar(r, T, y / focal, alto);
            let c = calado_color(u32(-wall.info.x - 100.0), vec2f(along, z / alto), u.time);
            if (c.a < 0.5) { continue; }
            s = Surface(c.rgb, 0.0);
        } else if (macizo) {
            let shift = vec2f(dot(r, T), y / focal) / max(abs(cross2(r, T)), 0.3);
            let uv = coral_parallax(codigo % 4u, vec2f(along, 1.0 - z), shift);
            var c = coral_color(codigo % 4u, uv, codigo / 4u) * 1.15;
            c *= 0.5 + 0.5 * smoothstep(0.0, 0.18, z);
            c *= 1.0 + 0.45 * smoothstep(alto - 0.06, alto, z) * step(alto, 0.99);
            s = Surface(c, 0.0);
        } else if (wall.info.x >= 0.0) {
            if (wall.info.y > 0.5) { along = distance(hit_at, wall.seg.zw); }  // puerta
            var shift = vec2f(dot(r, T), y / focal) / max(abs(cross2(r, T)), 0.2);
            if (wall.info.y > 0.5) { shift.x = -shift.x; }
            let uv2 = parallax(i32(wall.info.x), vec2f(along, 1.0 - z), shift);
            s = material(i32(wall.info.x), uv2, wall.color.rgb, max(0.0, log2(h.x * 64.0 / focal)));
        }
        let lit = s.color * wall.color.a / (1.0 + h.x * 0.12);
        prof = h.x;
        return mix(apply_effects(lit, p3, h.x), s.color, s.glow);
    }
    let d = focal * select(1.0 - u.ojo, u.ojo, y > 0.0) / max(abs(y), 0.5);
    let p = u.pos + d * ray_for(pixel.x);
    let cells = vec2i(textureDimensions(zones));
    let cell = clamp(vec2i(floor(p * u.grid)), vec2i(0), cells - 1);
    let ids = textureLoad(zones, cell, 0).rg * 255.0;  // r = piso, g = techo
    let layer = i32(round(select(ids.g, ids.r, y > 0.0)));
    if (y > 0.0 && layer == ABISMO) { return abismo(ray_for(pixel.x), d) / (1.0 + d * 0.12); }
    if (y < 0.0 && layer == CIELO) { return cielo(ray_for(pixel.x), -y / focal); }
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
