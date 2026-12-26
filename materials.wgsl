// Materiales: qué se ve en cada superficie, ANTES de la luz y los efectos.
//   id   : número de textura
//   uv   : coordenadas de la superficie en metros (se repiten cada metro)
//   base : color de la zona (piso/techo) o del SVG (pared)
//   lod  : nivel de mipmap según la distancia
struct Surface { color: vec3f, glow: f32 }   // glow 1 = ignora luz y efectos

const MADERA = 1;
const PASTO = 3;
const PORTAL = 4;

fn grain(id: i32, uv: vec2f, lod: f32) -> f32 {
    return textureSampleLevel(detail, sharp, uv, id, lod).r * 255.0 / 128.0;
}

// shift = cuánto se desplaza el UV por cada metro que se entra en la superficie
fn parallax(id: i32, uv: vec2f, shift: vec2f) -> vec2f {
    if (id > 2) { return uv; } 
    let max_depth = 0.06;                       // 6 cm de relieve
    var p = uv;
    for (var i = 0; i < 16; i++) {
        let depth = f32(i) / 16.0 * max_depth;
        p = uv + shift * depth;
        let surface = clamp((1.0 - grain(id, p, 0.0)) * 2.5, 0.0, 1.0) * max_depth;
        if (depth >= surface) { break; }
    }
    return p;
}

fn material(id: i32, uv: vec2f, base: vec3f, lod: f32) -> Surface {
    switch id {
        case PASTO: {      // se mece
            let sway = vec2f(sin(u.time * 1.5 + uv.y * 4.0) * 0.03, 0.0);
            return Surface(base * grain(id, uv + sway, lod), 0.0);
        }
        case PORTAL: {     // gira y brilla con luz propia
            let c = fract(uv) - 0.5;
            let wave = 0.5 + 0.5 * sin(length(c) * 30.0 - u.time * 5.0 + atan2(c.y, c.x) * 3.0);
            return Surface(mix(base, vec3f(0.5, 1.0, 1.0), wave), 0.7);
        }
        default: {
            return Surface(base * grain(id, uv, lod), 0.0);
        }
    }
}
