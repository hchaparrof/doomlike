// Tus efectos. Cada uno recibe el color ya calculado y devuelve uno nuevo.
//   color : RGB entre 0 y 1
//   p     : punto del mundo en metros (x, y en el mapa; z = altura, 0 piso, 1 techo)
//   dist  : distancia a la cámara en metros
// Disponibles: u.time (segundos), u.pos (jugador), u.portal

// 1) Resplandor del portal: luz celeste con anillos que se expanden
fn portal_glow(color: vec3f, p: vec3f, dist: f32) -> vec3f {
    let r = distance(p.xy, u.portal);
    let glow = exp(-r * 0.9);                                  // se apaga al alejarse
    let rings = pow(0.5 + 0.5 * sin(r * 9.0 - u.time * 4.0), 6.0);
    let cyan = vec3f(0.15, 0.85, 1.0);
    return color + cyan * glow * (0.25 + 0.75 * rings);
}

// 2) Antorcha: luz cálida que parpadea y niebla azulada a lo lejos
fn torch(color: vec3f, p: vec3f, dist: f32) -> vec3f {
    let flicker = 1.0 + 0.07 * sin(u.time * 11.0) + 0.05 * sin(u.time * 23.0 + 1.7);
    let light = flicker * 2.2 / (1.0 + dist * dist * 0.18);
    let warm = color * vec3f(1.25, 0.9, 0.6) * light;
    let fog = 1.0 - exp(-dist * 0.16);
    return mix(warm, vec3f(0.03, 0.04, 0.09), fog);
}
// 3) lava: 
fn lava(color: vec3f, p: vec3f) -> vec3f {
    if (p.z > 0.01) { return color; }          // solo el piso
    let wave = sin(p.x * 3.0 + u.time) * sin(p.y * 3.0 - u.time * 0.7);
    return color + vec3f(0.9, 0.3, 0.0) * max(wave, 0.0);
}
// La altura llega desde Python (renderer.agua): 0 piso, 1 techo; la cámara está en 0.5
fn agua(color: vec3f, p: vec3f, dist: f32) -> vec3f {
    let nivel = u.agua;
    let ojo_dentro = nivel > u.ojo;
    let punto_dentro = p.z < nivel;
    if (!ojo_dentro && !punto_dentro) { return color; }
    var hondo = dist;           // tramo del rayo que va bajo el agua
    var sup = p.xy;
    if (ojo_dentro != punto_dentro) {
        let t = clamp((u.ojo - nivel) / (u.ojo - p.z), 0.0, 1.0);   // dónde cruza la superficie
        sup = mix(u.pos, p.xy, t);
        hondo = dist * select(t, 1.0 - t, punto_dentro);
    }
    let onda = sin(sup.x * 7.0 + u.time * 1.6) * sin(sup.y * 6.0 - u.time * 1.3);
    let tinte = color * vec3f(0.35, 0.75, 0.8);
    let turbio = mix(tinte, vec3f(0.02, 0.10, 0.12), 1.0 - exp(-hondo * 0.6));
    return turbio + vec3f(0.10, 0.20, 0.20) * pow(max(onda, 0.0), 3.0)
              + vec3f(0.12, 0.18, 0.20) * abierto(sup);
}
const SOL = vec2f(0.5, 0.3);      // inclinación de los rayos

fn abierto(q: vec2f) -> f32 {
    let c = clamp(vec2i(floor(q * u.grid)), vec2i(0), vec2i(textureDimensions(zones)) - 1);
    return f32(i32(round(textureLoad(zones, c, 0).g * 255.0)) == CIELO);
}

fn luz_cielo(color: vec3f, p: vec3f) -> vec3f {
    let q = p.xy + SOL * (1.0 - p.z);
    var luz = abierto(q);
    luz += abierto(q + vec2f(0.12, 0.0)) + abierto(q - vec2f(0.12, 0.0));
    luz += abierto(q + vec2f(0.0, 0.12)) + abierto(q - vec2f(0.0, 0.12));
    luz /= 5.0;                                   // borde suave
    let a = sin(p.x * 7.0 + sin(p.y * 5.0 + u.time) * 1.5);
    let b = sin(p.y * 7.0 + sin(p.x * 5.0 - u.time * 0.8) * 1.5);
    let brillo = pow(1.0 - abs(a + b) * 0.5, 6.0);
    return color * (1.0 + luz * 0.7) + vec3f(0.25, 0.3, 0.25) * brillo * luz;
}
fn apply_effects(color: vec3f, p: vec3f, dist: f32) -> vec3f {
    var c = color;
    if ((u.effects & 2u) != 0u) { c = torch(c, p, dist); }
    if ((u.effects & 1u) != 0u) { c = portal_glow(c, p, dist); }   // encima de la niebla
    c = lava(c, p);
    c = agua(c, p, dist);
    c = luz_cielo(c, p);
    return clamp(c, vec3f(0.0), vec3f(1.0));
}
