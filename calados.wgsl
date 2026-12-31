// Paredes que dejan ver por detrás, con volumen. p.x = metros a lo largo, p.y = altura 0..1
// 0 fuego, 1 tubos, 2 hojas, 3 abanico, 4 anémona, 5 red, 6 jarcia
// Cada una son varios planos superpuestos con paralaje; cada forma tiene relieve y normal.
struct Cal { h: f32, col: vec3f, n: vec3f }     // h < 0: hueco
var<private> cal_desvio: vec2f;                 // cuánto se corre el dibujo por metro de fondo

fn cal_mirar(rayo: vec2f, T: vec2f, sube: f32, alto: f32) {
    cal_desvio = vec2f(dot(rayo, T), -sube / alto) / max(abs(rayo.x * T.y - rayo.y * T.x), 0.35);
}
fn cal_azar(n: f32) -> f32 { return fract(sin(n * 91.345 + 3.1) * 43758.5453); }
fn cal_ruido(p: vec2f) -> f32 {
    let i = floor(p); let f = fract(p); let s = f * f * (3.0 - 2.0 * f);
    let k = i.x + i.y * 57.0;
    return mix(mix(cal_azar(k), cal_azar(k + 1.0), s.x), mix(cal_azar(k + 57.0), cal_azar(k + 58.0), s.x), s.y);
}
// Volumen redondo: q = posición dentro de la forma en radios. Gana lo que más sobresale.
fn cal_bola(c: ptr<function, Cal>, q: vec2f, alza: f32, col: vec3f) {
    let r2 = dot(q, q);
    if (r2 >= 1.0) { return; }
    let z = sqrt(1.0 - r2);
    if (z + alza > (*c).h) { *c = Cal(z + alza, col, vec3f(q, z)); }
}
fn cal_vara(c: ptr<function, Cal>, p: vec2f, a: vec2f, b: vec2f, r0: f32, r1: f32, ca: vec3f, cb: vec3f, alza: f32) {
    let e = b - a;
    let t = clamp(dot(p - a, e) / dot(e, e), 0.0, 1.0);
    cal_bola(c, (p - a - e * t) / mix(r0, r1, t), alza, mix(ca, cb, t));
}

fn cal_fuego(c: ptr<function, Cal>, p: vec2f, t: f32) {
    let n = floor(p.x / 0.30);
    for (var v = -1.0; v <= 1.0; v += 1.0) {
        let i = n + v;
        let base = (i + 0.5) * 0.30;
        let alto = 0.60 + 0.34 * cal_azar(i);
        var a = vec2f(base, 0.0);
        for (var k = 1.0; k <= 4.0; k += 1.0) {
            let y = alto * k / 4.0;
            let b = vec2f(base + 0.05 * sin(k * 2.3 + i) + 0.006 * sin(t + i) * y, y);
            let claro = smoothstep(0.55, 1.0, y / alto);
            cal_vara(c, p + 0.012 * vec2f(sin(p.y * 70.0), sin(p.x * 80.0)), a, b, 0.062 - 0.007 * k, 0.055 - 0.007 * k, vec3f(0.62, 0.14, 0.02),
                     mix(vec3f(0.85, 0.36, 0.03), vec3f(1.0, 0.86, 0.42), claro), 0.1);
            let lado = select(-1.0, 1.0, (i32(k) & 1) == 0);
            let d = b + vec2f(lado * (0.08 + 0.08 * cal_azar(k * 7.0 + i)), 0.10 + 0.06 * cal_azar(k + i));
            cal_vara(c, p, b, d, 0.042, 0.026, vec3f(0.80, 0.27, 0.02), vec3f(1.0, 0.82, 0.38), 0.0);
            a = b;
        }
    }
}

fn cal_tubos(c: ptr<function, Cal>, p: vec2f, t: f32) {
    let n = floor(p.x / 0.14);
    for (var v = -1.0; v <= 1.0; v += 1.0) {
        let i = n + v;
        let h = 0.32 + 0.58 * cal_azar(i);
        let r = 0.048 + 0.030 * cal_azar(i + 7.0);
        let x = (i + 0.5) * 0.14 + (cal_azar(i + 3.0) - 0.5) * 0.14 * p.y + 0.006 * sin(t * 1.3 + i) * p.y;
        var col = mix(vec3f(0.40, 0.13, 0.55), vec3f(0.85, 0.38, 0.08), step(0.62, cal_azar(i + 5.0)));
        col *= 0.5 + 0.5 * p.y / h;
        let q = (p.x - x) / (r * (0.85 + 0.3 * p.y / h));
        let z = sqrt(max(1.0 - q * q, 0.0));
        let alza = cal_azar(i + 11.0) * 0.6;
        if (abs(q) < 1.0 && p.y < h && z + alza > (*c).h) {
            *c = Cal(z + alza, col, normalize(vec3f(q, 0.35 * sin(p.y * 90.0 + sin(p.x * 60.0)), z)));
        }
        let boca = vec2f(q, (p.y - h) / (r * 0.75));
        let m = length(boca);
        if (m < 1.12 && alza + 1.1 > (*c).h) {          // labio grueso y hueco oscuro
            let labio = (m - 0.78) / 0.34;
            if (abs(labio) < 1.0) {
                *c = Cal(alza + 1.1, col * 1.35, normalize(vec3f(boca / max(m, 0.01) * labio, 0.6)));
            } else if (m < 0.5) {
                *c = Cal(alza + 1.0, col * (0.04 + 0.3 * m), vec3f(0.0, 0.0, 1.0));
            }
        }
    }
}

fn cal_hojas(c: ptr<function, Cal>, p: vec2f, t: f32) {
    let celda = vec2f(0.19, 0.15);
    let n = floor(p / celda);
    for (var j = -1.0; j <= 1.0; j += 1.0) {
        for (var v = -1.0; v <= 1.0; v += 1.0) {
            let id = n + vec2f(v, j);
            let k = id.x * 13.0 + id.y * 57.0;
            let o = (id + vec2f(cal_azar(k), cal_azar(k + 1.0))) * celda;
            if (o.y > 0.84 || cal_azar(k + 4.0) < 0.2) { continue; }
            let a = (cal_azar(k + 2.0) - 0.5) * 2.0 + 0.10 * sin(t * 1.4 + k);
            let d = p - o;
            let q = vec2f(cos(a) * d.x - sin(a) * d.y, sin(a) * d.x + cos(a) * d.y);
            // copa: abanico que crece desde su base, con borde ondulado
            let s = q + vec2f(0.0, 0.08);
            let r = length(s) / (0.17 * (1.0 + 0.09 * sin(atan2(s.x, s.y) * 11.0 + k)));
            if (r >= 1.0 || abs(atan2(s.x, s.y)) > 1.1) { continue; }
            let alza = cal_azar(k + 6.0);
            if (alza + r * 0.4 <= (*c).h) { continue; }
            let ang = atan2(s.x, s.y);
            let costilla = sin(ang * 22.0);
            var col = mix(vec3f(0.10, 0.22, 0.10), mix(vec3f(0.22, 0.52, 0.24), vec3f(0.66, 0.66, 0.18), cal_azar(k + 3.0)), r);
            if (r > 0.88) { col = col * 1.3 + vec3f(0.12, 0.14, 0.05); }
            *c = Cal(alza + r * 0.4, col, normalize(vec3f(s.x * 4.0 + 0.45 * costilla, (r - 0.55) * 1.3, 0.75)));
        }
    }
}

fn cal_abanico(c: ptr<function, Cal>, p: vec2f, t: f32) {
    let n = floor(p.x / 0.8);
    let q = vec2f(p.x - (n + 0.5) * 0.8 - 0.025 * sin(t * 0.9 + n) * p.y, p.y - 0.06);
    let r = length(q);
    let a = atan2(q.x, q.y);
    let rosa = mix(vec3f(0.36, 0.02, 0.18), vec3f(0.92, 0.26, 0.42), smoothstep(0.1, 0.85, r));
    cal_vara(c, p, vec2f((n + 0.5) * 0.8, 0.0), vec2f((n + 0.5) * 0.8, 0.24), 0.060, 0.028, rosa * 0.6, rosa * 0.8, 0.8);
    if (r > 0.80 + 0.08 * sin(a * 9.0 + n * 4.0) || abs(a) > 1.3 || q.y < 0.0) { return; }
    let radios = (fract(a * 5.5 + 0.35 * sin(r * 14.0 + n)) - 0.5) * r / 5.5;
    let anillos = (fract(r * 13.0 + 0.3 * sin(a * 13.0)) - 0.5) / 13.0;
    let dir = q / max(r, 0.01);
    cal_bola(c, vec2f(dir.y, -dir.x) * radios / 0.017, 0.2, rosa);
    cal_bola(c, dir * anillos / 0.011, 0.0, rosa * 0.85);
    let poro = vec2f(radios, anillos) / 0.024;
    cal_bola(c, poro, 0.5, vec3f(1.0, 0.72, 0.48));
}

fn cal_anemona(c: ptr<function, Cal>, p: vec2f, t: f32) {
    let n = floor(p.x / 0.5);
    let o = (n + 0.5) * 0.5;
    for (var k = 0.0; k < 11.0; k += 1.0) {
        let dx = (k / 10.0 - 0.5) * 0.46;
        let h = 0.55 + 0.36 * cal_azar(k + n * 13.0);
        var a = vec2f(o + dx * 0.3, 0.18);
        for (var s = 1.0; s <= 3.0; s += 1.0) {
            let f = s / 3.0;
            let b = vec2f(o + dx * (0.3 + 0.75 * f) + 0.04 * sin(t * 1.8 + f * 4.0 + k) * f, mix(0.18, h, f));
            cal_vara(c, p, a, b, 0.030 - 0.005 * s, 0.026 - 0.005 * s,
                     mix(vec3f(0.55, 0.08, 0.28), vec3f(0.22, 0.70, 0.50), f - 0.33),
                     mix(vec3f(0.55, 0.08, 0.28), vec3f(0.22, 0.70, 0.50), f), cal_azar(k) * 0.5);
            a = b;
        }
        cal_bola(c, (p - a) / 0.027, 0.6, vec3f(1.0, 0.76, 0.42));
    }
    let q = vec2f((p.x - o) / 0.18, p.y / 0.28);
    let verruga = cal_ruido(p * vec2f(55.0, 40.0));
    cal_bola(c, q, 0.7, vec3f(0.42, 0.06, 0.20) * (0.6 + 0.8 * verruga));
}

// Percebes: conos pálidos con boca, como los de los crustáceos
fn cal_percebe(c: ptr<function, Cal>, p: vec2f, o: vec2f, r: f32) {
    let q = (p - o) / r;
    cal_bola(c, q, 1.0, vec3f(0.72, 0.68, 0.54) * (0.8 + 0.3 * sin(atan2(q.x, q.y) * 9.0)));
    if (length(q) < 0.32) { *c = Cal((*c).h, vec3f(0.10, 0.06, 0.05), vec3f(0.0, 0.0, 1.0)); }
}

fn cal_cabo(c: ptr<function, Cal>, lejos: f32, eje: vec2f, r: f32, largo: f32, alza: f32) {
    let q = eje * (lejos / r);
    let torzal = 0.72 + 0.28 * sin(largo * 230.0 + lejos / r * 3.0);
    cal_bola(c, q, alza, vec3f(0.42, 0.34, 0.20) * torzal);
}

fn cal_red(c: ptr<function, Cal>, p: vec2f, t: f32) {
    let y = p.y + 0.04 * sin(p.x * 3.3) + 0.012 * sin(t + p.x * 5.0);
    let cx = (fract(p.x / 0.32) - 0.5) * 0.32;
    cal_bola(c, vec2f(cx, (y - 0.91) * 0.8) / 0.052, 1.0, vec3f(0.55, 0.29, 0.11) * (0.8 + 0.4 * cal_ruido(p * 60.0)));
    cal_cabo(c, y - 0.91, vec2f(0.0, 1.0), 0.018, p.x, 0.6);
    if (y > 0.91 || y < 0.02) { return; }
    let roto = length(vec2f(fract(p.x / 1.3) - 0.55, (y - 0.42) * 1.3));
    if (roto < 0.19 + 0.06 * cal_ruido(p * 18.0)) { return; }
    let a = (fract((p.x + y) * 6.0) - 0.5) / 6.0;
    let b = (fract((p.x - y) * 6.0) - 0.5) / 6.0;
    let ea = (0.0835 - abs(a));         // distancia al hilo
    let eb = (0.0835 - abs(b));
    cal_cabo(c, ea * sign(a), vec2f(0.7, 0.7), 0.011, p.x - y, 0.1);
    cal_cabo(c, eb * sign(b), vec2f(0.7, -0.7), 0.011, p.x + y, 0.0);
    cal_bola(c, vec2f(ea, eb) / 0.020, 0.5, vec3f(0.50, 0.42, 0.24));
    let alga = cal_ruido(p * vec2f(9.0, 5.0));
    if ((*c).h >= 0.0 && alga > 0.62) { (*c).col = mix((*c).col, vec3f(0.12, 0.34, 0.14), (alga - 0.62) * 3.5); }
}

fn cal_jarcia(c: ptr<function, Cal>, p: vec2f, t: f32) {
    let x = (fract(p.x / 0.9) - 0.5) * 0.9 + 0.008 * sin(t * 0.7 + p.y * 3.0);
    let medio = mix(0.40, 0.10, p.y);
    cal_cabo(c, x, vec2f(1.0, 0.0), 0.028, p.y, 0.5);
    cal_cabo(c, x - medio, vec2f(1.0, 0.0), 0.028, p.y, 0.5);
    cal_cabo(c, x + medio, vec2f(1.0, 0.0), 0.028, p.y, 0.5);
    let comba = p.y + 0.028 * (1.0 - pow(x / medio, 2.0));
    let fl = (fract(comba * 6.0) - 0.5) / 6.0;
    if (abs(x) < medio) { cal_cabo(c, fl, vec2f(0.0, 1.0), 0.015, p.x, 0.0); }
    let fila = floor(comba * 6.0);
    let lado = floor(cal_azar(fila + floor(p.x / 0.9) * 7.0) * 3.0) - 1.0;
    cal_bola(c, vec2f(x - lado * medio, fl) / 0.040, 0.7, vec3f(0.34, 0.26, 0.15));
    for (var k = 0.0; k < 7.0; k += 1.0) {
        let h = cal_azar(k + floor(p.x / 0.9) * 31.0) * 0.75;
        let s = floor(cal_azar(k * 5.0 + 2.0) * 3.0) - 1.0;
        cal_percebe(c, vec2f(x, p.y), vec2f(s * mix(0.40, 0.10, h) + 0.02 * s, h), 0.022 + 0.018 * cal_azar(k + 9.0));
    }
}

fn cal_forma(tipo: u32, p: vec2f, t: f32) -> Cal {
    var c = Cal(-1.0, vec3f(0.0), vec3f(0.0, 0.0, 1.0));
    if (p.y < 0.0 || p.y > 1.0) { return c; }
    switch tipo {
        case 0u: { cal_fuego(&c, p, t); }
        case 1u: { cal_tubos(&c, p, t); }
        case 2u: { cal_hojas(&c, p, t); }
        case 3u: { cal_abanico(&c, p, t); }
        case 4u: { cal_anemona(&c, p, t); }
        case 5u: { cal_red(&c, p, t); }
        default: { cal_jarcia(&c, p, t); }
    }
    return c;
}

fn calado_color(tipo: u32, p: vec2f, t: f32) -> vec4f {
    let planos = select(3, 2, tipo >= 5u);
    for (var k = 0; k < planos; k++) {
        let f = f32(k);
        // cada plano: corrido por el paralaje, desfasado y algo más bajo que el anterior
        var q = p + cal_desvio * (f * 0.11) + vec2f(f * 0.437, 0.0);
        q.y *= 1.0 + f * 0.09;
        q = (floor(q * 128.0) + 0.5) / 128.0;          // grano de textura, como el resto
        var c = cal_forma(tipo, q, t + f * 2.0);
        if (c.h < 0.0) { continue; }
        if (tipo == 0u) {                               // coral de fuego: piel granulosa de pólipos
            let g = vec2f(cal_ruido(q * 75.0), cal_ruido(q * 75.0 + 19.0)) - 0.5;
            c.n += vec3f(g * 1.5, 0.0);
            c.col *= 0.8 + 0.6 * smoothstep(0.55, 0.85, cal_ruido(q * 48.0));
        }
        let n = normalize(c.n);
        let l = normalize(vec3f(-0.4 + 0.15 * sin(t * 0.7), 0.7, 0.6));    // la misma luz que los sprites
        let brillo = pow(max(dot(n, normalize(l + vec3f(0.0, 0.0, 1.0))), 0.0), 24.0);
        let mota = 0.82 + 0.36 * cal_ruido(floor(q * 64.0) * 0.73);
        var col = c.col * mota * (0.28 + 0.92 * max(dot(n, l), 0.0)) + vec3f(0.6, 0.75, 0.8) * brillo * 0.35;
        col *= 0.5 + 0.5 * smoothstep(0.0, 0.2, p.y);  // sombra en la base
        col = mix(col, vec3f(0.02, 0.09, 0.13), f * 0.34);
        return vec4f(col, 1.0);
    }
    return vec4f(0.0);
}
