"""Activa varios impactos por columna y el coral calado. Ejecutar una vez en la raíz.
Deja copias .bak. Si algo no coincide con tu código, no escribe nada."""
import re
from pathlib import Path


def patron(texto):
    return r"\s+".join(re.escape(t) for t in texto.split())


ARCHIVOS = {}


def cambiar(archivo, desde, nuevo, hasta=None):
    s = ARCHIVOS.setdefault(archivo, Path(archivo).read_text(encoding="utf-8"))
    p = patron(desde) + (r".*?" + patron(hasta) if hasta else "")
    hallados = list(re.finditer(p, s, re.S))
    if len(hallados) != 1:
        raise SystemExit(f"{archivo}: no encontré (una sola vez) «{desde}». No se cambió nada.")
    m = hallados[0]
    ARCHIVOS[archivo] = s[:m.start()] + nuevo(m.group(0)) + s[m.end():]


S = "shaders.wgsl"
cambiar(S, "@group(0) @binding(2) var<storage, read_write> hits_out: array<vec2f>;",
        lambda t: t + "\nconst CAPAS = 4u;      // paredes que recuerda cada columna")

cambiar(S, "var best = 1e9;", lambda t: """var best: array<vec2f, 4>;     // de cerca a lejos: (distancia, pared)
    for (var k = 0u; k < CAPAS; k++) { best[k] = vec2f(1e9, -1.0); }
    for (var i = 0u; i < u.count; i++) {
        let s = walls[i].seg;
        let edge = s.zw - s.xy;
        let w = s.xy - u.pos;
        let den = cross2(ray, edge);
        if (den < 1e-7) { continue; }                 // caras traseras fuera
        let t = cross2(w, edge) / den;
        let k = cross2(w, ray) / den;
        if (t <= 1e-4 || t >= best[CAPAS - 1u].x || k < 0.0 || k > 1.0) { continue; }
        var j = CAPAS - 1u;                           // inserción ordenada
        while (j > 0u && best[j - 1u].x > t) { best[j] = best[j - 1u]; j--; }
        best[j] = vec2f(t, f32(i));
    }
    for (var k = 0u; k < CAPAS; k++) { hits_out[id.x * CAPAS + k] = best[k]; }""",
        hasta="hits_out[id.x] = vec2f(best, hit);")

cambiar(S, "fn scene(pixel: vec2f) -> vec3f {", lambda t: """var<private> prof: f32 = 1e9;    // profundidad de la pared opaca (para los sprites)

// Dónde está calado el coral. along: metros a lo largo de la pared, z: altura 0..1
fn hueco(along: f32, z: f32) -> bool {
    let v = sin(along * 23.0 + sin(z * 17.0) * 2.0) * sin(z * 29.0 + sin(along * 13.0) * 2.0);
    return v > 0.2 && z > 0.1 && z < 0.9;            // marco macizo arriba y abajo
}

""" + t)

cambiar(S, "let h = hits[u32(pixel.x)]; if (h.y >= 0.0 && abs(y) < focal / h.x * 0.5) {",
        lambda t: """for (var capa = 0u; capa < CAPAS; capa++) {
        let h = hits[u32(pixel.x) * CAPAS + capa];
        if (h.y < 0.0 || abs(y) >= focal / h.x * 0.5) { break; }""")

cambiar(S, "let p3 = vec3f(hit_at, 0.5 - y * h.x / focal);", lambda t: t + """
        if (wall.info.z > 0.5 && hueco(dot(hit_at, normalize(wall.seg.zw - wall.seg.xy)), p3.z)) {
            continue;                                 // se ve lo que hay detrás
        }""")

cambiar(S, "return mix(apply_effects(lit, p3, h.x), s.color, s.glow);",
        lambda t: "prof = h.x;\n        " + t)

cambiar("sprites.wgsl", "let h = hits[u32(pixel.x)];", lambda t:
        "let wall_depth = prof;    // la pared opaca tapa lo que esté detrás",
        hasta="h.y >= 0.0);")
cambiar("sprites.wgsl", "let wall_depth = prof;", lambda t: t)

cambiar("gpu.py", "size=MAX_WIDTH * 8,", lambda t: "size=MAX_WIDTH * 8 * 4,")
cambiar("gpu.py", "i in doors, 0, 0]", lambda t: 'i in doors, m == "coral", 0]')

cambiar("partida.py", "arboles[sala.id] = arbol.getroot()", lambda t:
        """azar = random.Random(f"{self.seed}-coral-{id_}-{sala.id}")
            for e in arbol.getroot().iter(f"{{{NS}}}polyline"):
                if azar.random() < 0.4:               # solo piezas interiores
                    e.set("data-material", "coral")
            """ + t)

for nombre, texto in ARCHIVOS.items():
    original = Path(nombre)
    Path(nombre + ".bak").write_bytes(original.read_bytes())
    original.write_text(texto, encoding="utf-8")
print("Listo:", ", ".join(ARCHIVOS))
