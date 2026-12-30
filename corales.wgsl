// Corales macizos. tipo: 0 cerebro, 1 estrella, 2 porites, 3 órgano
// uv en metros sobre la pared (x = a lo largo, y = hacia abajo)
const RELIEVE = 0.11;       // metros de profundidad del paralaje

fn hash2(p: vec2f) -> vec2f {
    return fract(sin(vec2f(dot(p, vec2f(127.1, 311.7)), dot(p, vec2f(269.5, 183.3)))) * 43758.5453);
}
fn ruido2(p: vec2f) -> f32 {
    let i = floor(p); let f = fract(p); let s = f * f * (3.0 - 2.0 * f);
    return mix(mix(hash2(i).x, hash2(i + vec2f(1, 0)).x, s.x),
               mix(hash2(i + vec2f(0, 1)).x, hash2(i + vec2f(1, 1)).x, s.x), s.y);
}
fn celdas(p: vec2f) -> vec3f {          // (distancia al centro, vector al centro)
    let i = floor(p); let f = fract(p);
    var best = vec3f(8.0, 0.0, 0.0);
    for (var y = -1; y <= 1; y++) {
        for (var x = -1; x <= 1; x++) {
            let g = vec2f(f32(x), f32(y));
            let r = g + hash2(i + g) * 0.7 + 0.15 - f;
            let d = length(r);
            if (d < best.x) { best = vec3f(d, r); }
        }
    }
    return best;
}

// 0 = fondo del surco, 1 = cresta
fn coral_altura(tipo: u32, uv: vec2f) -> f32 {
    switch tipo {
        case 0u: {      // meandros: curvas de nivel de un ruido
            let n = ruido2(uv * 4.5) + 0.35 * ruido2(uv * 9.0);
            return pow(abs(sin(n * 17.0)), 0.45);
        }
        case 1u: {      // copas con tabiques radiales
            let c = celdas(uv * 9.0);
            let copa = smoothstep(0.08, 0.34, c.x) * (1.0 - 0.65 * smoothstep(0.38, 0.62, c.x));
            let tabique = 0.18 * sin(atan2(c.z, c.y) * 10.0) * smoothstep(0.1, 0.25, c.x) * step(c.x, 0.4);
            return clamp(copa + tabique, 0.0, 1.0);
        }
        case 2u: {      // bultos grandes con poros finos
            let bulto = 1.0 - celdas(uv * 4.0).x;
            let poro = smoothstep(0.1, 0.3, celdas(uv * 34.0).x);
            return clamp(bulto * 0.85 + poro * 0.18, 0.0, 1.0);
        }
        default: {      // tubos huecos apretados
            let d = celdas(uv * 13.0).x;
            return smoothstep(0.16, 0.28, d) * (1.0 - smoothstep(0.42, 0.56, d));
        }
    }
}

fn coral_parallax(tipo: u32, uv: vec2f, shift: vec2f) -> vec2f {
    var antes = uv;
    var p = uv;
    for (var i = 1; i <= 28; i++) {
        let hondo = f32(i) / 28.0;
        antes = p;
        p = uv + shift * hondo * RELIEVE;
        if (hondo >= 1.0 - coral_altura(tipo, p)) { break; }
    }
    return mix(antes, p, 0.5);
}

// Color con relieve e iluminación propios
fn coral_color(tipo: u32, uv: vec2f, tono: u32) -> vec3f {
    var valle = array<vec3f, 8>(
        vec3f(0.16,0.24,0.10), vec3f(0.42,0.10,0.16), vec3f(0.42,0.27,0.05), vec3f(0.22,0.02,0.04),
        vec3f(0.30,0.15,0.05), vec3f(0.07,0.22,0.20), vec3f(0.24,0.12,0.34), vec3f(0.18,0.05,0.28));
    var cresta = array<vec3f, 8>(
        vec3f(0.72,0.80,0.36), vec3f(1.00,0.56,0.46), vec3f(0.98,0.80,0.24), vec3f(0.90,0.16,0.14),
        vec3f(0.92,0.62,0.30), vec3f(0.40,0.86,0.66), vec3f(0.76,0.56,0.90), vec3f(0.66,0.30,0.86));
    let i = tipo + 4u * tono;
    let h = coral_altura(tipo, uv);
    let e = 0.004;
    let g = vec2f(coral_altura(tipo, uv + vec2f(e, 0.0)) - h, coral_altura(tipo, uv + vec2f(0.0, e)) - h) / e;
    let n = normalize(vec3f(-g * RELIEVE * 0.6, 1.0));
    let luz = max(dot(n, normalize(vec3f(-0.4, -0.7, 0.55))), 0.0);
    let base = mix(valle[i], cresta[i], smoothstep(0.1, 0.95, h));
    let mota = 0.85 + 0.3 * ruido2(uv * 60.0);
    return base * mota * (0.35 + 0.9 * luz) * (0.6 + 0.4 * h);
}
