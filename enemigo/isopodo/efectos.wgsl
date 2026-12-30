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
