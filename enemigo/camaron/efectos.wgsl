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
