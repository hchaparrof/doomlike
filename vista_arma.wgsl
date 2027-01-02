// Dibujo común de las armas. Los fx_ de cada arma se insertan en // <efectos>.
struct U {
    size: vec2f, time: f32, destello: f32,
    ambiente: vec3f, agua: f32,
    boca: vec2f, vista: vec2f,
}
struct I { a: vec4f, b: vec4f, c: vec4f }     // fila x + capa, fila y + efecto... ver vs

@group(0) @binding(0) var<uniform> u: U;
@group(0) @binding(1) var<storage, read> piezas: array<f32>;
@group(0) @binding(2) var img: texture_2d_array<f32>;
@group(0) @binding(3) var smp: sampler;

struct V {
    @builtin(position) pos: vec4f,
    @location(0) uv: vec2f,
    @location(1) ref_pos: vec2f,
    @location(2) @interpolate(flat) i: u32,
}

fn a_clip(r: vec2f) -> vec4f {                 // pantalla de referencia -> NDC
    let k = u.size.y / 600.0;
    let px = vec2f(u.size.x * 0.5 + (r.x - 480.0) * k, r.y * k);
    return vec4f(px.x / u.size.x * 2.0 - 1.0, 1.0 - px.y / u.size.y * 2.0, 0.0, 1.0);
}

fn esquina(v: u32) -> vec2f {
    var q = array<vec2f, 6>(vec2f(0,0), vec2f(1,0), vec2f(0,1), vec2f(0,1), vec2f(1,0), vec2f(1,1));
    return q[v];
}

@vertex fn vs(@builtin(vertex_index) v: u32, @builtin(instance_index) i: u32) -> V {
    let o = i * 16u;
    let uv = esquina(v);
    let p = vec3f(uv * 256.0, 1.0);
    let r = vec2f(dot(vec3f(piezas[o], piezas[o+1u], piezas[o+2u]), p),
                  dot(vec3f(piezas[o+3u], piezas[o+4u], piezas[o+5u]), p));
    return V(a_clip(r), uv, r, i);
}

// <efectos>

@fragment fn fs(v: V) -> @location(0) vec4f {
    let o = v.i * 16u;
    let capa = i32(piezas[o+6u]);
    let efecto = u32(piezas[o+7u]);
    let valor = piezas[o+8u];
    let hondo = piezas[o+9u];
    let brillo = piezas[o+10u];
    let alfa = piezas[o+11u];
    let relieves = i32(textureNumLayers(img)) / 2;
    let ex = normalize(vec2f(piezas[o], piezas[o+3u]));       // ejes de la pieza en pantalla
    let ey = normalize(vec2f(piezas[o+1u], piezas[o+4u]));

    // paralaje: la mirada sale del centro de la pantalla, en el espacio de la pieza
    let mira = (v.ref_pos - vec2f(480.0, 300.0)) / 600.0 + u.vista;
    let paso = vec2f(dot(mira, ex), dot(mira, ey)) * hondo;
    // cono: la pieza se estrecha o ensancha a lo largo (perspectiva falsa)
    var uv0 = v.uv;
    let cono = piezas[o+12u];
    if (cono != 0.0) {
        let factor = max(1.0 + cono * (v.uv.y * 256.0 - 128.0) / 60.0, 0.05);
        uv0.x = 0.5 + (v.uv.x - 0.5) / factor;
    }
    var uv = uv0;
    for (var k = 0; k < 12; k++) {
        let d = f32(k) / 12.0;
        uv = uv0 + paso * d;
        if (d >= 1.0 - textureSampleLevel(img, smp, uv, capa + relieves, 0.0).a) { break; }
    }
    var base = textureSampleLevel(img, smp, uv, capa, 0.0);
    if (any(uv < vec2f(0.0)) || any(uv > vec2f(1.0))) { base = vec4f(0.0); }

    var n = textureSampleLevel(img, smp, uv, capa + relieves, 0.0).xyz * 2.0 - 1.0;
    let plano = ex * n.x - ey * n.y;                           // normal girada con la pieza
    n = normalize(vec3f(plano.x, -plano.y, n.z));
    let clave = normalize(vec3f(-0.5, 0.65, 0.6));
    let difusa = max(dot(n, clave), 0.0);
    let espejo = pow(max(dot(n, normalize(clave + vec3f(0.0, 0.0, 1.0))), 0.0), 40.0);
    let borde = pow(1.0 - n.z, 2.0);
    var c = base.rgb * (u.ambiente * 0.75 + vec3f(0.65) * difusa);
    c += vec3f(0.55, 0.75, 0.85) * espejo * 0.55 + u.ambiente * borde * 0.6;   // mojado
    // cáusticas: solo con agua
    let q = v.ref_pos * 0.035;
    let onda = sin(q.x + sin(q.y * 1.3 + u.time * 1.4) * 1.6) + sin(q.y + sin(q.x * 1.1 - u.time) * 1.6);
    c += vec3f(0.18, 0.32, 0.32) * pow(1.0 - abs(onda) * 0.5, 5.0) * u.agua * max(n.y + 0.5, 0.0);
    // el fogonazo alumbra el arma desde la boca
    let hacia = vec3f((u.boca.x - v.ref_pos.x), (v.ref_pos.y - u.boca.y), 90.0);
    let cae = 1.0 / (1.0 + dot(hacia.xy, hacia.xy) / 40000.0);
    c += (base.rgb * 1.6 + 0.15) * vec3f(1.0, 0.65, 0.3) * max(dot(n, normalize(hacia)), 0.0) * cae * u.destello;
    c = mix(c, base.rgb, brillo);

    let fx = aplicar_fx(efecto, vec2f(uv.x, 1.0 - uv.y), valor, base);
    let a = base.a * alfa;
    let rgb = c * a * (1.0 - fx.a) + fx.rgb * fx.a * alfa;    // premultiplicado
    return vec4f(rgb, a * (1.0 - fx.a) + fx.a * alfa);
}

// ---------- partículas de pantalla ----------
@group(0) @binding(4) var<storage, read> motas: array<vec4f>;
struct M { @builtin(position) pos: vec4f, @location(0) q: vec2f, @location(1) @interpolate(flat) t: f32 }

@vertex fn vs_p(@builtin(vertex_index) v: u32, @builtin(instance_index) i: u32) -> M {
    let m = motas[i];
    let q = esquina(v) * 2.0 - 1.0;
    return M(a_clip(m.xy + q * m.z), q, m.w);
}

@fragment fn fs_p(m: M) -> @location(0) vec4f {
    let tipo = u32(m.t);
    let vida = fract(m.t);
    let r = length(m.q);
    if (r > 1.0) { discard; }
    if (tipo == 0u) {                       // burbuja: aro y reflejo
        let aro = smoothstep(0.55, 0.85, r) * smoothstep(1.0, 0.9, r);
        let luz = smoothstep(0.3, 0.0, length(m.q - vec2f(-0.35, -0.35)));
        let a = (aro * 0.8 + luz + 0.08) * vida;
        return vec4f(vec3f(0.75, 0.93, 1.0) * a, a);
    }
    if (tipo == 1u) {                       // chispa: suma luz
        let l = pow(1.0 - r, 2.0) * vida;
        return vec4f(vec3f(1.0, 0.75, 0.35) * l * 1.6, l * 0.2);
    }
    let a = (1.0 - r) * vida * 0.45;        // humo: turbio oscuro
    return vec4f(vec3f(0.05, 0.08, 0.1) * a, a);
}
