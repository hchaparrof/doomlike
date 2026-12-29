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
