// Sprites: láminas que miran a la cámara. giro = rotación sobre su centro; layer = capa + 1024 * material.
struct Sprite { pos: vec2f, size: vec2f, layer: f32, glow: f32, z: f32, giro: f32 }

@group(0) @binding(10) var<storage, read> sprite_list: array<Sprite>;
@group(0) @binding(11) var sprite_images: texture_2d_array<f32>;

// <efectos>
// uv: 0..1 sobre la parte (y hacia arriba); valor: lo manda Python; base: color del dibujo.
// Devuelve color + opacidad que se superpone con luz propia. u.time está disponible.
fn fx_brillo_metal(uv: vec2f, valor: f32, base: vec4f) -> vec4f {
    if (base.a <= 0.0) { return vec4f(0.0); }
    var puntos = array<vec2f, 3>(vec2f(0.30, 0.42), vec2f(0.68, 0.36), vec2f(0.40, 0.72));
    var luz = 0.0;
    for (var i = 0u; i < 3u; i++) {
        let t = fract(u.time * 0.9 + f32(i) / 3.0);
        let d = uv - puntos[i];
        let onda = exp(-pow((length(d) - t * 0.55) * 22.0, 2.0)) * (1.0 - t);
        let cruz = exp(-abs(d.x * d.y) * 1400.0) * exp(-length(d) * 16.0);
        luz += onda + cruz * max(0.0, 1.0 - t * 2.5) * 1.5;
    }
    let acero = mix(vec3f(0.45, 0.55, 0.68), vec3f(1.0), clamp(luz, 0.0, 1.0));
    return vec4f(acero, valor * clamp(0.3 + luz, 0.0, 1.0));
}

// Antena: pulsos que suben desde la base (el centro del cuadro); más rápidos cuanta más carga.
fn fx_carga(uv: vec2f, valor: f32, base: vec4f) -> vec4f {
    if (base.a <= 0.0) { return vec4f(0.0); }
    let r = length(uv - vec2f(0.5)) * 2.0;
    let pulso = pow(0.5 + 0.5 * sin(r * 22.0 - u.time * (5.0 + valor * 12.0)), 6.0);
    let color = mix(vec3f(0.2, 0.9, 0.8), vec3f(1.0), pulso * valor);
    return vec4f(color, clamp(valor * (0.2 + pulso), 0.0, 1.0));
}

// Partículas sobre la cabeza: chispas que suben y un anillo que se expande.
fn fx_chispas(uv: vec2f, valor: f32, base: vec4f) -> vec4f {
    var luz = 0.0;
    for (var i = 1u; i <= 18u; i++) {
        let azar = fract(sin(f32(i) * vec2f(12.99, 78.23)) * 43758.5);
        let t = fract(u.time * (0.7 + azar.y) + azar.x);
        let p = vec2f(0.5 + (azar.x - 0.5) * (0.3 + t) + 0.04 * sin(u.time * 9.0 + f32(i)), 0.15 + t * 0.75);
        luz += exp(-length((uv - p) * vec2f(1.3, 1.0)) * 70.0) * (1.0 - t) * 2.5;
    }
    let onda = fract(u.time * 1.6);
    luz += exp(-pow((length(uv - vec2f(0.5, 0.35)) - onda * 0.45) * 30.0, 2.0)) * (1.0 - onda) * 0.6;
    return vec4f(0.6, 1.0, 0.95, clamp(luz * valor, 0.0, 1.0));
}

// Mirilla del casco de buzo: una luz enferma que parpadea.
fn fx_ojo_buzo(uv: vec2f, valor: f32, base: vec4f) -> vec4f {
    let r = length(uv - vec2f(0.5, 0.48));
    let parpadeo = 0.75 + 0.25 * sin(u.time * 13.0) * sin(u.time * 3.1);
    let luz = exp(-r * r * 90.0) * parpadeo;
    return vec4f(0.75, 1.0, 0.45, clamp(luz * valor * 1.2, 0.0, 0.9));
}

// Destellos de casa nueva.
fn fx_estreno(uv: vec2f, valor: f32, base: vec4f) -> vec4f {
    var luz = 0.0;
    for (var i = 1u; i <= 8u; i++) {
        let azar = fract(sin(f32(i) * vec2f(91.7, 47.3)) * 43758.5);
        let d = uv - (0.15 + 0.7 * azar);
        let late = max(0.0, sin(u.time * 9.0 + f32(i) * 2.0));
        luz += (exp(-abs(d.x * d.y) * 2500.0) * exp(-length(d) * 18.0)) * late;
    }
    return vec4f(1.0, 0.95, 0.65, clamp(luz * valor * 1.8, 0.0, 1.0));
}

// Luces del camarón abisal: una fila de puntos que laten en cadena.
fn fx_fotoforos(uv: vec2f, valor: f32, base: vec4f) -> vec4f {
    if (base.a <= 0.0) { return vec4f(0.0); }
    var luz = 0.0;
    for (var i = 0u; i < 3u; i++) {
        let p = vec2f(0.32 + 0.18 * f32(i), 0.42 + 0.05 * f32(i % 2u));
        let late = 0.5 + 0.5 * sin(u.time * (3.0 + valor * 6.0) - f32(i) * 1.4);
        luz += exp(-length(uv - p) * 28.0) * (0.3 + late);
    }
    return vec4f(0.45, 0.9, 1.0, clamp(luz * valor * 1.6, 0.0, 1.0));
}

// La muda: el caparazón vacío y translúcido, segmento a segmento, que se desvanece.
fn fx_fantasma(uv: vec2f, valor: f32, base: vec4f) -> vec4f {
    var alfa = 0.0;
    for (var i = 0u; i < 6u; i++) {
        let k = f32(i) / 5.0;
        let centro = vec2f(0.5 - 0.28 * sin(k * 2.9), 0.82 - 0.62 * k);
        let radio = 0.15 - 0.075 * k;
        let r = length(uv - centro) / radio;
        if (r <= 1.0) { alfa = max(alfa, 0.15 + 0.6 * smoothstep(0.65, 1.0, r)); }
    }
    let cola = uv - vec2f(0.5, 0.17);
    if (abs(cola.y) < cola.x * 0.6 && cola.x < 0.17) { alfa = max(alfa, 0.4); }
    let brillo = 0.15 * sin(u.time * 5.0 + uv.y * 20.0);
    return vec4f(0.75 + brillo, 0.85, 0.95, valor * alfa);
}

// Nieve marina: copos que caen despacio, unos más brillantes que otros.
fn fx_nieve(uv: vec2f, valor: f32, base: vec4f) -> vec4f {
    var luz = 0.0;
    for (var i = 1u; i <= 22u; i++) {
        let azar = fract(sin(f32(i) * vec2f(37.1, 91.7)) * 43758.5);
        let y = fract(azar.y - u.time * (0.05 + 0.08 * azar.x));
        let p = vec2f(0.08 + 0.84 * azar.x + 0.03 * sin(u.time + f32(i)), y);
        luz += exp(-length((uv - p) * vec2f(1.4, 1.0)) * (70.0 + 60.0 * azar.y)) * sin(y * 3.14159) * 2.2;
    }
    return vec4f(0.8, 0.93, 1.0, clamp(luz * valor, 0.0, 0.9));
}

// El surco: una franja oscura de sedimento removido por donde pasó.
fn fx_surco(uv: vec2f, valor: f32, base: vec4f) -> vec4f {
    let q = (uv - vec2f(0.5)) * 2.0;
    let turbio = 0.8 + 0.2 * sin(uv.x * 23.0 + u.time * 2.0) * sin(uv.y * 11.0);
    return vec4f(0.03, 0.05, 0.08, valor * clamp(1.0 - dot(q, q), 0.0, 1.0) * turbio * 0.85);
}

// Remolino: brazos en espiral y burbujas que caen hacia el centro.
fn fx_remolino(uv: vec2f, valor: f32, base: vec4f) -> vec4f {
    let q = (uv - 0.5) * 2.0;
    let r = length(q);
    if (r > 1.0 || r < 0.05) { return vec4f(0.0); }
    let a = atan2(q.y, q.x);
    let brazo = pow(0.5 + 0.5 * sin(a * 3.0 + r * 14.0 + u.time * 9.0), 4.0);
    let burbuja = pow(0.5 + 0.5 * sin(a * 7.0 - r * 9.0), 12.0) * pow(0.5 + 0.5 * sin(r * 24.0 + u.time * 11.0), 8.0);
    let borde = smoothstep(1.0, 0.55, r) * smoothstep(0.05, 0.3, r);
    let color = mix(vec3f(0.1, 0.55, 0.75), vec3f(0.85, 1.0, 1.0), clamp(brazo * 0.6 + burbuja, 0.0, 1.0));
    return vec4f(color, valor * borde * clamp(brazo * 0.55 + burbuja * 1.2, 0.0, 0.75));
}

fn aplicar_fx(id: u32, uv: vec2f, valor: f32, base: vec4f) -> vec4f {
    switch id {
        case 1u: { return fx_brillo_metal(uv, valor, base); }
        case 2u: { return fx_carga(uv, valor, base); }
        case 3u: { return fx_chispas(uv, valor, base); }
        case 4u: { return fx_estreno(uv, valor, base); }
        case 5u: { return fx_fantasma(uv, valor, base); }
        case 6u: { return fx_fotoforos(uv, valor, base); }
        case 7u: { return fx_nieve(uv, valor, base); }
        case 8u: { return fx_ojo_buzo(uv, valor, base); }
        case 9u: { return fx_remolino(uv, valor, base); }
        case 10u: { return fx_surco(uv, valor, base); }
        default: { return vec4f(0.0); }
    }
}
// </efectos>

// material 1: caparazón mojado, con mapa de normales en la capa siguiente
fn shade(albedo: vec3f, texel: vec2i, capa: i32, mat: i32, mirror: f32, c: f32, sn: f32) -> vec3f {
    if (mat != 1) { return albedo; }
    var n = textureLoad(sprite_images, texel, capa + 1, 0).xyz * 2.0 - 1.0;
    n.x *= mirror;
    n = normalize(vec3f(c * n.x - sn * n.y, sn * n.x + c * n.y, n.z));
    let light = normalize(vec3f(-0.4 + 0.15 * sin(u.time * 0.7), 0.7, 0.6));
    let diffuse = max(dot(n, light), 0.0);
    let spec = pow(max(dot(n, normalize(light + vec3f(0.0, 0.0, 1.0))), 0.0), 24.0);
    return albedo * (0.4 + 0.75 * diffuse) + vec3f(0.6, 0.75, 0.8) * spec * 0.5;
}

fn draw_sprites(pixel: vec2f, behind: vec3f) -> vec3f {
    let focal = u.size.x * 0.5 / u.half_tan;
    let x = pixel.x / u.size.x * 2.0 - 1.0;
    let y = pixel.y - u.size.y * 0.5;
    let forward = vec2f(cos(u.angle), sin(u.angle));
    let right = vec2f(-forward.y, forward.x);
    let wall_depth = prof;    // la pared opaca tapa lo que esté detrás
    var color = behind;
    for (var i = 0u; i < arrayLength(&sprite_list); i++) {
        let s = sprite_list[i];
        if (s.layer < 0.0) { break; }
        let rel = s.pos - u.pos;
        let depth = dot(rel, forward);
        let marcado = s.glow > 1.5;
        let tapado = depth >= wall_depth;
        if (depth < 0.1 || (tapado && !marcado) || s.size.y <= 0.0) { continue; }
        let z = u.ojo - y * depth / focal;
        let d = vec2f(depth * x * u.half_tan - dot(rel, right), z - s.z - s.size.y * 0.5);
        let c = cos(s.giro);
        let sn = sin(s.giro);
        let uv = vec2f(c * d.x + sn * d.y, -sn * d.x + c * d.y) / s.size + 0.5;
        if (any(uv < vec2f(0.0)) || any(uv >= vec2f(1.0))) { continue; }
        let cells = vec2f(textureDimensions(sprite_images));
        let at = min(vec2i(vec2f(uv.x, 1.0 - uv.y) * cells), vec2i(cells) - 1);
        let code = u32(s.layer);    // capa 8 bits, material 2, efecto 8, valor 6
        let capa = i32(code & 255u);
        let texel = textureLoad(sprite_images, at, capa, 0);
        let fx = aplicar_fx((code >> 10u) & 255u, uv, f32(code >> 18u) / 63.0, texel);
        if (texel.a <= 0.0 && fx.a <= 0.0) { continue; }
        if (tapado) {                       // silueta plana sobre la pared
            color = mix(color, vec3f(1.0, 0.35, 0.15), 0.6);
            continue;
        }
        let albedo = shade(texel.rgb, at, capa, i32((code >> 8u) & 3u), sign(s.size.x), c, sn);
        let p3 = vec3f(u.pos + depth * ray_for(pixel.x), z);
        let lit = apply_effects(albedo / (1.0 + depth * 0.12), p3, depth);
        // Llegan del más lejano al más cercano: cada uno se mezcla encima
        color = mix(color, mix(lit, texel.rgb, min(s.glow, 1.0)), texel.a);
        color = mix(color, fx.rgb, fx.a);     // el efecto brilla con luz propia
    }
    return color;
}
