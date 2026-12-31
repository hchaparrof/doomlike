"""Vista de las paredes caladas en perspectiva.   python vista_calados.py  ->  calados.png"""
from pathlib import Path

import pygame
import wgpu

ESCENA = '''
struct B { a: vec2f, b: vec2f, alto: f32, tipo: u32, tono: u32, r: u32 }
@vertex fn vs(@builtin(vertex_index) i: u32) -> @builtin(position) vec4f {
    return vec4f(f32((i << 1u) & 2u) * 2.0 - 1.0, f32(i & 2u) * 2.0 - 1.0, 0.0, 1.0);
}
fn cruz(a: vec2f, b: vec2f) -> f32 { return a.x * b.y - a.y * b.x; }
// silueta abombada: la altura varía a lo largo de la pieza
fn cima(b: B, s: f32) -> f32 {
    let L = length(b.b - b.a);
    let k = clamp(s / L * 2.0 - 1.0, -1.0, 1.0);
    return b.alto * (0.72 + 0.28 * sqrt(max(1.0 - k * k, 0.0))) + 0.035 * sin(s * 11.0) * sin(s * 4.3);
}
@fragment fn fs(@builtin(position) px: vec4f) -> @location(0) vec4f {
    var bs = array<B, 8>(
        B(vec2f(2.5,-1.95), vec2f(2.2,-0.95), 0.80, 0u, 1u, 0u),
        B(vec2f(2.3,-0.90), vec2f(2.3,0.0), 0.85, 1u, 1u, 0u),
        B(vec2f(2.4,0.05), vec2f(2.4,0.95), 0.75, 2u, 1u, 0u),
        B(vec2f(2.2,1.0), vec2f(2.5,1.9), 0.62, 0u, 0u, 0u),
        B(vec2f(3.9,-2.9), vec2f(3.6,-1.5), 1.00, 3u, 1u, 0u),
        B(vec2f(3.7,-1.4), vec2f(3.7,0.0), 0.60, 4u, 1u, 0u),
        B(vec2f(3.8,0.1), vec2f(3.8,1.3), 1.00, 5u, 1u, 0u),
        B(vec2f(3.7,1.4), vec2f(3.4,2.7), 1.00, 6u, 1u, 0u));
    let focal = 480.0 / 0.65;
    let ray = vec2f(1.0, (px.x - 480.0) / 480.0 * 0.65);
    let y = px.y - 250.0;
    let dz = -y / focal;                       // z(t) = 0.5 + dz * t
    var mejor = 1e9;
    var color = mix(vec3f(0.02,0.09,0.14), vec3f(0.10,0.34,0.42), clamp(0.5 - px.y / 540.0 + 0.3, 0.0, 1.0));
    if (dz < 0.0) {
        let t = -0.5 / dz;
        let p = ray * t;
        color = vec3f(0.55,0.48,0.34) * (0.75 + 0.35 * ruido2(p * 25.0) + 0.1 * sin(p.x * 14.0 + ruido2(p * 3.0) * 6.0));
        mejor = t;
    }
    for (var i = 0; i < 8; i++) {
        let b = bs[i];
        let T = normalize(b.b - b.a);
        var N = vec2f(-T.y, T.x);
        if (dot(ray, N) > 0.0) { N = -N; }     // N mira hacia la cámara
        let G = 0.17;                          // medio grosor
        let den = dot(ray, N);
        if (abs(den) < 1e-4) { continue; }
        let tin = dot(b.a + N * G, N) / den;
        let tout = dot(b.a - N * G, N) / den;
        let p = ray * tin;
        let s = dot(p - b.a, T);
        if (tin <= 0.0 || tin >= mejor || s < 0.0 || s > length(b.b - b.a)) { continue; }
        let z = 0.5 + dz * tin;
        let h = cima(b, s);
        if (b.tono == 1u) {
            if (z >= 0.0 && z <= b.alto) {
                cal_mirar(ray, T, y / focal, b.alto);
                let k = calado_color(b.tipo, vec2f(s, z / b.alto), 1.0);
                if (k.a > 0.5) { color = k.rgb; mejor = tin; }
            }
            continue;
        }
        if (z >= 0.0 && z <= h) {
            var shift = vec2f(dot(ray, T), y / focal) / max(abs(cruz(ray, T)), 0.3);
            let uv = coral_parallax(b.tipo, vec2f(s, 1.0 - z), shift);
            var c = coral_color(b.tipo, uv, b.tono);
            c *= 0.45 + 0.55 * smoothstep(0.0, 0.18, z);           // sombra en la base
            c *= 1.0 + 0.5 * smoothstep(h - 0.06, h, z);           // borde superior iluminado
            color = c; mejor = tin;
        } else if (z > h && dz < 0.0) {        // tapa: el coral queda por debajo del ojo
            let t = (h - 0.5) / dz;
            if (t > tin && t < tout && t < mejor) {
                let q = ray * t;
                color = coral_color(b.tipo, vec2f(dot(q - b.a, T), dot(q - b.a, N)), b.tono) * 1.25;
                mejor = t;
            }
        }
    }
    let niebla = 1.0 - exp(-min(mejor, 12.0) * 0.11);
    return vec4f(mix(color * 1.15, vec3f(0.05,0.22,0.30), niebla), 1.0);
}
'''


def main():
    device = wgpu.gpu.request_adapter_sync().request_device_sync()
    module = device.create_shader_module(
        code=(Path(__file__).parent / "corales.wgsl").read_text(encoding="utf-8")
        + (Path(__file__).parent / "calados.wgsl").read_text(encoding="utf-8") + ESCENA)
    pipeline = device.create_render_pipeline(
        layout="auto", vertex={"module": module, "entry_point": "vs"},
        fragment={"module": module, "entry_point": "fs", "targets": [{"format": "rgba8unorm"}]})
    tex = device.create_texture(size=(960, 540, 1), format="rgba8unorm",
                                usage=wgpu.TextureUsage.RENDER_ATTACHMENT | wgpu.TextureUsage.COPY_SRC)
    enc = device.create_command_encoder()
    pase = enc.begin_render_pass(color_attachments=[{
        "view": tex.create_view(), "load_op": "clear", "store_op": "store"}])
    pase.set_pipeline(pipeline)
    pase.draw(3)
    pase.end()
    device.queue.submit([enc.finish()])
    datos = device.queue.read_texture({"texture": tex}, {"bytes_per_row": 3840, "rows_per_image": 540},
                                      (960, 540, 1))
    pygame.image.save(pygame.image.frombytes(bytes(datos), (960, 540), "RGBA"), "calados.png")
    print("Guardado calados.png")


if __name__ == "__main__":
    main()
