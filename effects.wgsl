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

fn apply_effects(color: vec3f, p: vec3f, dist: f32) -> vec3f {
    var c = color;
    if ((u.effects & 2u) != 0u) { c = torch(c, p, dist); }
    if ((u.effects & 1u) != 0u) { c = portal_glow(c, p, dist); }   // encima de la niebla
    c = lava(c, p);
    return clamp(c, vec3f(0.0), vec3f(1.0));
}
