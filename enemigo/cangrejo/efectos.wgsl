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
