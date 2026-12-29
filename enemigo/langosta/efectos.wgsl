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
