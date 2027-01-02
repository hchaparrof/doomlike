// Generado por modelar.py
// Nivel de aire: baja con la munición, hierve y se pone rojo al final.
fn fx_aire(uv: vec2f, valor: f32, base: vec4f) -> vec4f {
    if (base.a <= 0.5) { return vec4f(0.0); }
    let p = vec2f(uv.x, 1.0 - uv.y) * 256.0 - vec2f(104.30, 130.40);
    let s = dot(p, vec2f(-0.59, -0.80)) / 20.37;     // 0 = atrás
    let t = dot(p, vec2f(0.80, -0.59)) / 4.5;
    if (s < 0.03 || s > 0.97 || abs(t) > 0.8) { return vec4f(0.0); }
    var c = vec3f(0.02, 0.07, 0.09);
    if (s < valor) {
        c = mix(vec3f(0.95, 0.2, 0.1), vec3f(0.2, 0.9, 0.82), smoothstep(0.15, 0.35, valor));
        let b = sin(s * 38.0 - u.time * 6.0) * sin(t * 4.0 + s * 13.0 + u.time * 3.0);
        c += vec3f(0.5) * pow(max(b, 0.0), 5.0);
    }
    c += vec3f(0.3) * exp(-pow((t + 0.4) * 3.5, 2.0));
    return vec4f(c, 0.96);
}

// Fogonazo visto desde atrás: corona irregular alrededor del cañón y anillo de presión.
fn fx_fogonazo(uv: vec2f, valor: f32, base: vec4f) -> vec4f {
    let q = vec2f(uv.x, 1.0 - uv.y) * 256.0 - vec2f(107.09, 95.47);
    let r = length(q) / 44.0;
    let a = atan2(q.y, q.x);
    let lengua = 0.6 + 0.22 * sin(a * 5.0 + u.time * 47.0) + 0.18 * sin(a * 11.0 - u.time * 31.0);
    let fuego = smoothstep(lengua, lengua * 0.2, r);
    let anillo = exp(-pow((r - 0.88) * 12.0, 2.0)) * 0.3;
    var color = mix(vec3f(1.0, 0.45, 0.12), vec3f(1.0, 0.95, 0.75), smoothstep(0.55, 0.1, r));
    color = mix(color, vec3f(0.7, 0.95, 1.0), step(0.75, r));
    return vec4f(color, clamp(fuego + anillo, 0.0, 1.0));
}
