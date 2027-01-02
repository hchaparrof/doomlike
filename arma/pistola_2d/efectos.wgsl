// Ventana del cargador: el líquido baja con la munición, en 10 marcas.
fn fx_aire(uv: vec2f, valor: f32, base: vec4f) -> vec4f {
    if (base.a <= 0.5) { return vec4f(0.0); }
    let p = vec2f(uv.x, 1.0 - uv.y) * 256.0;
    if (p.x < 119.0 || p.x > 137.0 || p.y < 94.0 || p.y > 162.0) { return vec4f(0.0); }
    let s = (162.0 - p.y) / 68.0;                               // 0 = abajo
    var c = vec3f(0.03, 0.09, 0.11);
    let onda = 0.018 * sin(u.time * 6.0 + p.x * 0.4);
    if (valor > 0.001 && s < valor + onda) {
        c = select(vec3f(1.0, 0.24, 0.12), vec3f(0.2, 0.92, 0.8), valor > 0.25);
        if (s > valor - 0.05) { c = vec3f(0.88, 1.0, 0.97); }
    } else if (valor <= 0.25) {                                 // casi vacío: parpadea
        c = mix(c, vec3f(0.55, 0.05, 0.03), 0.5 + 0.5 * sin(u.time * 8.0));
    }
    if (fract(s * 10.0) < 0.1) { c = c * 0.35; }                // marcas
    return vec4f(c, 1.0);
}
