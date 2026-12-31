// Partículas en GPU: compute las emite y simula; cada una se pinta como un quad.
struct U {
    size: vec2f, pos: vec2f,
    angle: f32, half_tan: f32, time: f32, dt: f32,
    emisores: u32, cuadro: u32, agua: f32, ojo: f32,   // agua: altura 0..1
    banco: array<vec4f, 3>,     // x, y, altura, fracción que queda
    marcha: array<vec4f, 3>,    // vx, vy, susto, -
    luz: array<vec4f, 4>,       // huecos del techo: x0, y0, x1, y1
    cascada: array<vec4f, 4>,   // cortinas: x0, y0, x1, y1
    cuantas: vec4f,             // huecos, cascadas
}
struct P { pos: vec3f, vida: f32, vel: vec3f, total: f32, tipo: u32, azar: f32, r0: f32, r1: f32 }
struct E { pos: vec3f, tipo: u32, dir: vec3f, inicio: u32, cuantos: u32, r0: u32, r1: u32, r2: u32 }
struct Wall { seg: vec4f, color: vec4f, info: vec4f }

@group(0) @binding(0) var<uniform> u: U;
@group(0) @binding(1) var<storage, read_write> sim: array<P>;
@group(0) @binding(2) var<storage, read> emisores: array<E>;
@group(0) @binding(3) var<storage, read> vista: array<P>;
@group(0) @binding(4) var<storage, read> hits: array<vec2f>;
@group(0) @binding(5) var<storage, read> walls: array<Wall>;
@group(0) @binding(6) var overlay: texture_2d<f32>;

const AMBIENTE = 1536u;     // debe coincidir con particulas.py
const POR_BANCO = 384u;     // krill por banco
const FIJAS = 2688u;        // AMBIENTE + 3 * POR_BANCO
const LUCES = 768u;         // motas en los rayos de sol
const SITUADAS = 4992u;     // FIJAS + LUCES + 1536 de cascada
const SOL = vec2f(0.5, 0.3);  // igual que en effects.wgsl
const RADIO = 6.0;          // metros de ambiente alrededor del jugador

// ---------- estilos: aquí se retoca el aspecto ----------
// color.a = opacidad. forma: x=radio (m), y=vida (s), z=gravedad (z/s2), w=freno
// mov: x=dispersión, y=empuje vertical, z=turbulencia, w=brillo (1 = luz pura, se suma)
struct Estilo { color: vec4f, forma: vec4f, mov: vec4f }
fn estilo(t: u32) -> Estilo {
    switch t {
        case 0u: { return Estilo(vec4f(0.75,0.85,0.90,0.45), vec4f(0.006,9.0,-0.015,0.8), vec4f(0.03,0.0,0.05,0.2)); }  // nieve marina
        case 1u: { return Estilo(vec4f(0.30,1.00,0.75,0.80), vec4f(0.009,6.0, 0.0,  1.0), vec4f(0.05,0.0,0.14,1.0)); }  // plancton
        case 2u: { return Estilo(vec4f(0.70,0.92,1.00,0.75), vec4f(0.022,2.5, 0.35, 1.5), vec4f(0.15,0.1,0.35,0.5)); }  // burbuja
        case 3u: { return Estilo(vec4f(0.07,0.02,0.12,0.75), vec4f(0.090,2.4,-0.02, 2.6), vec4f(0.90,0.1,0.20,0.0)); }  // tinta
        case 4u: { return Estilo(vec4f(0.55,0.47,0.34,0.35), vec4f(0.060,1.8,-0.06, 3.0), vec4f(0.45,0.12,0.08,0.0)); } // sedimento
        case 5u: { return Estilo(vec4f(1.00,0.70,0.25,1.00), vec4f(0.012,0.6,-1.60, 1.2), vec4f(2.20,0.5,0.0,1.0)); }   // chispa
        case 6u: { return Estilo(vec4f(1.00,0.50,0.12,0.90), vec4f(0.010,1.6, 0.12, 0.9), vec4f(0.14,0.1,0.30,1.0)); }  // brasa
        case 7u: { return Estilo(vec4f(0.35,0.95,1.00,0.90), vec4f(0.016,1.8, 0.18, 0.8), vec4f(0.20,0.05,0.25,1.0)); } // portal
        case 9u:  { return Estilo(vec4f(0.45,0.01,0.02,0.85), vec4f(0.075,2.8,-0.05, 2.8), vec4f(0.80,0.1,0.15,0.0)); } // sangre
        case 10u: { return Estilo(vec4f(1.00,0.48,0.34,0.95), vec4f(0.011,1.0, 0.0,  0.0), vec4f(0.0, 0.0,0.0, 0.35)); } // krill
        case 11u: { return Estilo(vec4f(1.00,0.90,0.60,0.85), vec4f(0.012,5.0, 0.0,  0.0), vec4f(0.0,0.0,0.0,1.0)); }   // mota de sol
        case 12u: { return Estilo(vec4f(0.75,0.90,1.00,0.70), vec4f(0.010,1.0,-1.5,  0.0), vec4f(0.0,0.0,0.0,0.6)); }   // gota
        case 13u: { return Estilo(vec4f(0.90,0.97,1.00,0.35), vec4f(0.022,0.5,-1.8,  1.0), vec4f(0.0,0.0,0.0,0.5)); }   // salpicadura
        default: { return Estilo(vec4f(0.80,0.95,1.00,0.50), vec4f(0.018,0.45,0.10, 3.0), vec4f(0.12,0.0,0.10,0.8)); }  // estela
    }
}

fn pcg(n: u32) -> u32 {
    let s = n * 747796405u + 2891336453u;
    let w = ((s >> ((s >> 28u) + 4u)) ^ s) * 277803737u;
    return (w >> 22u) ^ w;
}
fn azar(n: u32) -> f32 { return f32(pcg(n) >> 8u) / 16777216.0; }

// Todo menos chispas, brasas y portal pertenece al agua
fn acuatico(t: u32) -> bool { return t < 5u || (t >= 8u && t <= 10u); }

fn nacer(i: u32, tipo: u32, origen: vec3f, dir: vec3f) -> P {
    let k = pcg(i) + u.cuadro * 7919u;
    let s = estilo(tipo);
    let a = azar(k) * 6.2832;
    let h = azar(k + 1u) * 2.0 - 1.0;
    let esfera = vec3f(cos(a) * sqrt(1.0 - h * h), sin(a) * sqrt(1.0 - h * h), h);
    var p: P;
    p.tipo = tipo;
    p.azar = azar(k + 2u);
    p.total = s.forma.y * (0.6 + 0.8 * azar(k + 3u));
    p.vida = p.total;
    p.vel = esfera * s.mov.x * (0.3 + 0.7 * azar(k + 4u)) + dir + vec3f(0.0, 0.0, s.mov.y);
    p.pos = origen + esfera * 0.05;
    if (tipo == 7u) {   // portal: anillo en el suelo que sube
        p.pos = origen + vec3f(cos(a), sin(a), 0.0) * 0.38;
        p.vel = vec3f(-sin(a), cos(a), 0.0) * 0.35 + vec3f(0.0, 0.0, 0.1);
    }
    if (acuatico(tipo) && tipo != 8u) {     // lo que nace más arriba cae dentro del agua
        p.pos.z = min(p.pos.z, u.agua * 0.8);
    }
    return p;
}

fn ambiente(i: u32) -> P {
    let k = pcg(i * 13u) + u.cuadro * 104729u;
    let r = sqrt(azar(k)) * RADIO;
    let a = azar(k + 1u) * 6.2832;
    let origen = vec3f(u.pos + r * vec2f(cos(a), sin(a)), 0.02 + max(u.agua - 0.04, 0.0) * azar(k + 2u));
    return nacer(i, select(0u, 1u, i % 6u == 0u), origen, vec3f(0.0));
}

// Cada krill persigue su propio sitio dentro de la nube y esquiva al jugador
fn nadar(i: u32) -> P {
    let j = i - AMBIENTE;
    let b = j / POR_BANCO;
    let banco = u.banco[b];
    let marcha = u.marcha[b];
    var p = sim[i];
    if (f32(j % POR_BANCO) >= banco.w * f32(POR_BANCO)) {     // ya lo atraparon
        p.vida = 0.0;
        return p;
    }
    let k = i * 31u;
    let giro = select(-1.0, 1.0, b != 1u) * (1.2 + azar(k) * 1.6);
    let a = azar(k + 1u) * 6.2832 + u.time * giro;
    let r = (0.08 + 0.42 * sqrt(azar(k + 2u))) * (1.0 + 0.7 * marcha.z);
    let h = (azar(k + 3u) - 0.5) * 0.36 + 0.05 * sin(u.time * 3.0 + azar(k + 4u) * 6.28);
    let fondo = min(banco.z, u.agua * 0.6);      // el banco nada dentro del agua
    let sitio = vec3f(banco.xy, fondo) + vec3f(cos(a) * r, sin(a) * r, h * min(1.0, u.agua * 1.5));
    if (p.vida <= 0.0 || distance(p.pos.xy, banco.xy) > 2.5) {
        p.pos = sitio;
        p.vel = vec3f(0.0);
        p.tipo = 10u;
        p.azar = azar(k + 5u);
    }
    p.vida = 1.0;
    p.total = 1.0;
    let lejos = p.pos.xy - u.pos;
    let d = max(length(lejos), 0.01);
    let huida = vec3f(lejos / d, 0.0) * max(0.0, 0.7 - d) * 14.0;
    p.vel += ((sitio - p.pos) * (14.0 + 10.0 * p.azar) + huida) * u.dt;
    p.vel = mix(p.vel, vec3f(marcha.xy, p.vel.z), min(1.0, 2.5 * u.dt));
    p.vel *= exp(-1.2 * u.dt);
    p.pos += p.vel * u.dt;
    p.pos.z = clamp(p.pos.z, 0.02, max(u.agua - 0.02, 0.02));
    return p;
}

// Motas de luz y agua que cae: nacen según la geometría de la sala
fn situada(i: u32) -> P {
    var p = sim[i];
    let luz = i < FIJAS + LUCES;
    let n = u32(select(u.cuantas.y, u.cuantas.x, luz));
    if (n == 0u) { p.vida = 0.0; return p; }
    let c = i % n;
    let k = pcg(i) + u.cuadro * 7919u;
    p.vida -= u.dt;
    if (p.vida <= 0.0) {
        let primera = p.total == 0.0;
        p.azar = azar(k);
        if (luz) {
            let h = u.luz[c];
            let a = azar(k + 1u) * 6.2832;
            let punto = (h.xy + h.zw) * 0.5 + (h.zw - h.xy) * 0.5 * sqrt(azar(k + 2u)) * vec2f(cos(a), sin(a));
            let z = 0.03 + 0.94 * azar(k + 3u);
            p.tipo = 11u;
            p.pos = vec3f(punto - SOL * (1.0 - z), z);      // sobre el mismo rayo que luz_cielo
            p.vel = vec3f(azar(k + 4u) - 0.5, azar(k + 5u) - 0.5, -0.4 * azar(k + 6u)) * 0.07;
            p.total = 3.0 + 4.0 * azar(k + 7u);
        } else {
            let s = u.cascada[c];
            let eje = normalize(s.zw - s.xy);
            let lado = vec2f(-eje.y, eje.x) * (azar(k + 2u) - 0.5);
            p.tipo = 12u;
            p.pos = vec3f(mix(s.xy, s.zw, azar(k + 1u)) + lado * 0.14, 0.98);
            p.vel = vec3f(lado * 0.1, -0.5 - 0.5 * azar(k + 3u));
            p.total = 1.6;
        }
        p.vida = p.total;
        if (primera) { p.vida *= azar(k + 9u); }
    }
    if (p.tipo != 11u) { p.vel.z -= 1.6 * u.dt; }
    p.pos += p.vel * u.dt;
    let suelo = max(u.agua, 0.02);
    if (p.tipo == 12u && p.pos.z <= suelo) {        // la gota rompe contra el agua o el piso
        let a = azar(k + 4u) * 6.2832;
        p.tipo = 13u;
        p.pos.z = suelo;
        p.vel = vec3f(vec2f(cos(a), sin(a)) * (0.15 + 0.5 * azar(k + 5u)), 0.25 + 0.45 * azar(k + 6u));
        p.total = 0.25 + 0.4 * azar(k + 7u);
        p.vida = p.total;
    }
    return p;
}

@compute @workgroup_size(64)
fn simular(@builtin(global_invocation_id) id: vec3u) {
    let i = id.x;
    let n = arrayLength(&sim);
    if (i >= n) { return; }
    var p = sim[i];
    if (i < AMBIENTE) {
        if (p.vida <= 0.0 || distance(p.pos.xy, u.pos) > RADIO) {
            let primera = p.total == 0.0;
            p = ambiente(i);
            if (primera) { p.vida *= azar(i + 5u); }     // edades repartidas
        }
    } else if (i < FIJAS) {
        sim[i] = nadar(i);
        return;
    } else if (i < SITUADAS) {
        sim[i] = situada(i);
        return;
    } else {
        // anillo: cada emisor reclama un tramo; si se llena, pisa lo más viejo
        let libres = n - SITUADAS;
        for (var e = 0u; e < u.emisores; e++) {
            let em = emisores[e];
            if ((i - SITUADAS + libres - em.inicio) % libres < em.cuantos) {
                p = nacer(i, em.tipo, em.pos, em.dir);
            }
        }
    }
    if (p.vida > 0.0) {
        let s = estilo(p.tipo);
        let f = p.azar * 40.0;
        let remolino = vec3f(sin(u.time * 1.3 + p.pos.y * 3.0 + f),
                             cos(u.time * 1.1 + p.pos.x * 3.0 + f),
                             sin(u.time * 0.9 + f) * 0.5);
        p.vel += (vec3f(0.0, 0.0, s.forma.z) + remolino * s.mov.z) * u.dt;
        p.vel *= exp(-s.forma.w * u.dt);
        p.pos += p.vel * u.dt;
        p.vida -= u.dt;
        if (p.pos.z < 0.02) {       // rebota y se asienta en el suelo
            p.pos.z = 0.02;
            p.vel = vec3f(p.vel.xy * 0.5, abs(p.vel.z) * 0.3);
        }
        if (acuatico(p.tipo) && p.pos.z > u.agua - 0.02) {
            if (p.tipo == 2u || p.tipo == 8u) { p.vida = 0.0; }   // burbujas: revientan arriba
            p.pos.z = max(u.agua - 0.02, 0.02);
        }
        if (p.pos.z > 0.98) {
            if (p.tipo == 2u) { p.vida = 0.0; }          // la burbuja revienta
            p.pos.z = 0.98;
        }
    }
    sim[i] = p;
}

struct V {
    @builtin(position) pos: vec4f,
    @location(0) uv: vec2f,
    @location(1) color: vec4f,
    @location(2) @interpolate(flat) depth: f32,
    @location(3) @interpolate(flat) dato: vec3f,   // tipo, azar, brillo
}

fn proyectar(p: vec3f) -> vec3f {       // (pixel x, pixel y, profundidad)
    let adelante = vec2f(cos(u.angle), sin(u.angle));
    let derecha = vec2f(-adelante.y, adelante.x);
    let rel = p.xy - u.pos;
    let d = dot(rel, adelante);
    let focal = u.size.x * 0.5 / u.half_tan;
    let k = focal / max(d, 0.05);
    return vec3f(u.size.x * 0.5 + dot(rel, derecha) * k, u.size.y * 0.5 + (u.ojo - p.z) * k, d);
}

@vertex
fn vs(@builtin(vertex_index) v: u32, @builtin(instance_index) i: u32) -> V {
    var out: V;
    let p = vista[i];
    let c = proyectar(p.pos);
    // con poca agua hay menos nieve y plancton, para no apelmazarlos
    let sobra = i < AMBIENTE && fract(p.azar * 7.31) > u.agua * 1.2;
    if (p.vida <= 0.0 || c.z < 0.15 || sobra) {
        out.pos = vec4f(2.0, 2.0, 0.0, 1.0);        // fuera de pantalla
        return out;
    }
    let s = estilo(p.tipo);
    let edad = 1.0 - p.vida / p.total;
    var radio = s.forma.x * (0.6 + 0.8 * p.azar);
    if (p.tipo == 3u || p.tipo == 4u || p.tipo == 9u) { radio *= 0.5 + 2.0 * edad; }     // las nubes crecen
    let real = radio * u.size.x * 0.5 / u.half_tan / c.z;
    let px = clamp(real, 1.2, u.size.x * 0.12);
    var corners = array<vec2f, 6>(vec2f(-1,-1), vec2f(1,-1), vec2f(-1,1), vec2f(-1,1), vec2f(1,-1), vec2f(1,1));
    let q = corners[v];
    var eje = vec2f(1.0, 0.0);
    var largo = px;
    if (p.tipo == 5u || p.tipo == 12u) {             // chispas y gotas estiradas según su velocidad
        let cola = proyectar(p.pos - p.vel * 0.04);
        let d = c.xy - cola.xy;
        if (cola.z > 0.1 && length(d) > 0.5) {
            eje = normalize(d);
            largo = px + min(length(d), 60.0);
        }
    }
    if (p.tipo == 10u) {                             // cuerpo alargado hacia donde nada
        let d = proyectar(p.pos + p.vel * 0.05).xy - c.xy;
        if (length(d) > 0.05) { eje = normalize(d); }
        largo = px * 2.4;
    }
    let s2 = c.xy + eje * q.x * largo + vec2f(-eje.y, eje.x) * q.y * px;
    out.pos = vec4f(s2.x / u.size.x * 2.0 - 1.0, 1.0 - s2.y / u.size.y * 2.0, 0.0, 1.0);
    out.uv = q;
    var entra = smoothstep(0.0, 0.12, edad);
    var sale = 1.0 - smoothstep(0.6, 1.0, edad);
    if (p.tipo == 10u) { entra = 1.0; sale = 1.0; }   // el krill no envejece
    var alfa = s.color.a * entra * sale * min(1.0, real / 1.2 + 0.25);
    alfa *= smoothstep(0.15, 0.6, c.z);              // no tapan la cámara
    var rgb = s.color.rgb;
    if (p.tipo == 5u || p.tipo == 6u) { rgb = mix(rgb, vec3f(0.8, 0.1, 0.05), edad); }   // se enfrían
    if (p.tipo == 1u) { alfa *= 0.35 + 0.65 * pow(0.5 + 0.5 * sin(u.time * 2.5 + p.azar * 60.0), 3.0); }
    rgb *= mix(1.0 / (1.0 + c.z * 0.12), 1.0, s.mov.w);
    out.color = vec4f(rgb, alfa);
    out.depth = c.z;
    out.dato = vec3f(f32(p.tipo), p.azar, s.mov.w);
    return out;
}

fn calado(along: f32, z: f32) -> bool {     // igual que hueco() en shaders.wgsl
    let v = sin(along * 23.0 + sin(z * 17.0) * 2.0) * sin(z * 29.0 + sin(along * 13.0) * 2.0);
    return v > 0.2 && z > 0.1 && z < 0.9;
}

fn agujero(info: vec4f, along: f32, z: f32) -> bool {
    if (info.x < -50.0) {
        return calado_color(u32(-info.x - 100.0), vec2f(along, z / info.w), u.time).a < 0.5;
    }
    return calado(along, z);
}

// Distancia a la primera pared opaca en ese píxel
fn muro(pix: vec2f) -> f32 {
    let x = pix.x / u.size.x * 2.0 - 1.0;
    let adelante = vec2f(cos(u.angle), sin(u.angle));
    let rayo = adelante + vec2f(-adelante.y, adelante.x) * x * u.half_tan;
    let focal = u.size.x * 0.5 / u.half_tan;
    for (var k = 0u; k < 4u; k++) {
        let h = hits[u32(pix.x) * 4u + k];
        if (h.y < 0.0) { break; }
        let w = walls[u32(h.y)];
        let z = u.ojo - (pix.y - u.size.y * 0.5) * h.x / focal;
        if (z > w.info.w) { continue; }     // la pared no llega tan alto
        cal_mirar(rayo, normalize(w.seg.zw - w.seg.xy), (u.ojo - z) / h.x, w.info.w);
        if (w.info.z > 0.5 && agujero(w.info, dot(u.pos + h.x * rayo, normalize(w.seg.zw - w.seg.xy)), z)) { continue; }
        return h.x;
    }
    return 1e9;
}

// ---------- la cortina de una cascada ----------
struct C { @builtin(position) pos: vec4f, @location(0) @interpolate(flat) i: u32 }

@vertex
fn vs_cortina(@builtin(vertex_index) v: u32, @builtin(instance_index) i: u32) -> C {
    return C(vec4f(f32((v << 1u) & 2u) * 2.0 - 1.0, f32(v & 2u) * 2.0 - 1.0, 0.0, 1.0), i);
}

@fragment
fn fs_cortina(c: C) -> @location(0) vec4f {
    let pixel = vec2i(c.pos.xy);
    if (all(pixel < vec2i(textureDimensions(overlay))) && textureLoad(overlay, pixel, 0).a > 0.0) { discard; }
    let s = u.cascada[c.i];
    let x = c.pos.x / u.size.x * 2.0 - 1.0;
    let adelante = vec2f(cos(u.angle), sin(u.angle));
    let rayo = adelante + vec2f(-adelante.y, adelante.x) * x * u.half_tan;
    let e = s.zw - s.xy;
    let w = s.xy - u.pos;
    let den = rayo.x * e.y - rayo.y * e.x;
    if (abs(den) < 1e-6) { discard; }
    let t = (w.x * e.y - w.y * e.x) / den;
    let k = (w.x * rayo.y - w.y * rayo.x) / den;
    let z = u.ojo - (c.pos.y - u.size.y * 0.5) * t * u.half_tan / (u.size.x * 0.5);
    if (t < 0.05 || k < 0.0 || k > 1.0 || z < 0.0 || z > 1.0 || t > muro(c.pos.xy)) { discard; }
    let a = k * length(e);
    let caida = z * 5.0 + u.time * 4.0;
    let hilo = sin(a * 31.0 + sin(a * 11.0) * 2.0) * 0.5 + 0.5;
    let chorro = sin(caida * 2.0 + sin(a * 17.0) * 5.0) * 0.5 + 0.5;
    let blanco = pow(hilo * chorro, 2.0) + smoothstep(0.14, 0.0, z - max(u.agua, 0.0)) * step(u.agua, z) * 0.8;
    let borde = smoothstep(0.0, 0.08, k) * smoothstep(1.0, 0.92, k);
    let alfa = clamp(0.28 + 0.5 * blanco, 0.0, 0.85) * borde * smoothstep(0.05, 0.5, t);
    let color = mix(vec3f(0.12, 0.42, 0.55), vec3f(0.85, 0.96, 1.0), clamp(blanco, 0.0, 1.0));
    return vec4f(color / (1.0 + t * 0.08) * alfa, alfa);
}

@fragment
fn fs(v: V) -> @location(0) vec4f {
    let pixel = vec2i(v.pos.xy);
    if (all(pixel < vec2i(textureDimensions(overlay))) && textureLoad(overlay, pixel, 0).a > 0.0) {
        discard;                                    // el minimapa queda encima
    }
    // Oclusión con los impactos que ya calculó trace()
    var cerca = 1.0;
    let x = v.pos.x / u.size.x * 2.0 - 1.0;
    let adelante = vec2f(cos(u.angle), sin(u.angle));
    let rayo = adelante + vec2f(-adelante.y, adelante.x) * x * u.half_tan;
    let focal = u.size.x * 0.5 / u.half_tan;
    for (var k = 0u; k < 4u; k++) {
        let h = hits[u32(pixel.x) * 4u + k];
        if (h.y < 0.0) { break; }
        let w = walls[u32(h.y)];
        let z = u.ojo - (v.pos.y - u.size.y * 0.5) * h.x / focal;
        if (z > w.info.w) { continue; }     // la pared no llega tan alto
        cal_mirar(rayo, normalize(w.seg.zw - w.seg.xy), (u.ojo - z) / h.x, w.info.w);
        if (w.info.z > 0.5 && agujero(w.info, dot(u.pos + h.x * rayo, normalize(w.seg.zw - w.seg.xy)), z)) { continue; }
        if (v.depth > h.x) { discard; }
        cerca = clamp((h.x - v.depth) * 8.0, 0.0, 1.0);
        break;
    }
    let r = length(v.uv);
    let tipo = u32(v.dato.x);
    // corte exacto en la superficie: nada acuático asoma por encima
    let altura = u.ojo - (v.pos.y - u.size.y * 0.5) * v.depth / focal;
    if (acuatico(tipo) && altura > u.agua) { discard; }
    var forma = smoothstep(1.0, 0.2, r);
    var rgb = v.color.rgb;
    if (tipo == 2u) {                               // burbuja: borde fino y reflejo
        let borde = smoothstep(0.55, 0.85, r) * smoothstep(1.0, 0.9, r);
        let brillo = smoothstep(0.3, 0.0, length(v.uv - vec2f(-0.35, -0.35)));
        forma = borde + brillo + 0.08 * step(r, 0.9);
        rgb = mix(rgb, vec3f(1.0), brillo);
    } else if (tipo == 10u) {                       // krill: cuerpo, ojo y lomo claro
        forma = smoothstep(1.0, 0.6, r);
        rgb = mix(rgb, vec3f(1.0, 0.85, 0.75), smoothstep(0.0, 0.7, v.uv.y) * 0.5);
        rgb = mix(rgb, vec3f(0.05), smoothstep(0.3, 0.15, length((v.uv - vec2f(0.6, 0.0)) * vec2f(1.6, 1.0))));
    } else if (tipo == 3u || tipo == 4u || tipo == 9u) {          // nubes de borde irregular
        let q = v.uv * 3.0 + v.dato.y * 20.0;
        let n = sin(q.x * 1.7 + sin(q.y * 2.3 + u.time)) * sin(q.y * 1.9 + sin(q.x * 2.1 - u.time));
        forma = smoothstep(1.0, 0.0, r + n * 0.3);
    } else if (v.dato.z > 0.9) {                    // luz: núcleo blanco y halo
        let nucleo = smoothstep(0.45, 0.0, r);
        forma = nucleo + 0.45 * max(0.0, 1.0 - r) * max(0.0, 1.0 - r);
        rgb = mix(rgb, vec3f(1.0), nucleo * 0.6);
    }
    let a = clamp(v.color.a * forma * cerca, 0.0, 1.0);
    // Alfa premultiplicado: brillo 1 suma luz; brillo 0 tapa
    return vec4f(rgb * a, a * (1.0 - v.dato.z));
}
