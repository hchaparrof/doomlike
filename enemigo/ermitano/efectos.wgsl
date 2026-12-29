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
