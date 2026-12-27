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
const AGUA: f32 = 0.25;    // altura: 0 piso, 1 techo (la cámara está en 0.5)

fn agua(color: vec3f, p: vec3f, dist: f32) -> vec3f {
    if (p.z >= AGUA) { return color; }
    // tramo del rayo que va bajo el agua
    let t = (0.5 - AGUA) / (0.5 - p.z);       // dónde cruza la superficie
    let hondo = dist * (1.0 - t);
    let sup = mix(u.pos, p.xy, t);
    let onda = sin(sup.x * 7.0 + u.time * 1.6) * sin(sup.y * 6.0 - u.time * 1.3);
    let tinte = color * vec3f(0.35, 0.75, 0.8);
    let turbio = mix(tinte, vec3f(0.02, 0.10, 0.12), 1.0 - exp(-hondo * 0.6));
    return turbio + vec3f(0.10, 0.20, 0.20) * pow(max(onda, 0.0), 3.0);
}
fn apply_effects(color: vec3f, p: vec3f, dist: f32) -> vec3f {
    var c = color;
    if ((u.effects & 2u) != 0u) { c = torch(c, p, dist); }
    if ((u.effects & 1u) != 0u) { c = portal_glow(c, p, dist); }   // encima de la niebla
    c = lava(c, p);
    c = agua(c, p, dist);
    return clamp(c, vec3f(0.0), vec3f(1.0));
}
