"""Corales macizos y paredes con altura.   python parche_corales.py
Una sola vez, después de parche_cascadas.py. Necesita corales.wgsl en la carpeta."""
from pathlib import Path

AQUI = Path(__file__).parent
TEXTOS = {}

BUCLE = '''    for (var capa = 0u; capa < CAPAS; capa++) {
        let h = hits[u32(pixel.x) * CAPAS + capa];
        if (h.y < 0.0) { break; }
        let z = 0.5 - y * h.x / focal;
        if (z < 0.0 || z > 1.0) { break; }          // antes se llega al piso o al techo
        let wall = walls[u32(h.y)];
        let r = ray_for(pixel.x);
        let T = normalize(wall.seg.zw - wall.seg.xy);
        let hit_at = u.pos + h.x * r;
        var along = dot(hit_at, T);
        let macizo = wall.info.x < -1.5;            // coral macizo
        let codigo = u32(max(-wall.info.x - 2.0, 0.0));
        var alto = wall.info.w;
        if (macizo && alto < 0.99) { alto += 0.035 * sin(along * 11.0) * sin(along * 4.3); }
        if (z > alto) {                             // pasa por encima
            if (y <= 0.0) { continue; }
            let t = (0.5 - alto) * focal / y;       // ¿cae sobre la tapa?
            if (t <= h.x || t > h.x + min(0.2 / max(abs(cross2(r, T)), 0.05), 0.5)) { continue; }
            let q = u.pos + t * r;
            var c = wall.color.rgb;
            if (macizo) {
                c = coral_color(codigo % 4u, vec2f(dot(q, T), dot(q, vec2f(-T.y, T.x))), codigo / 4u);
            }
            prof = t;
            return apply_effects(c * 1.2 / (1.0 + t * 0.12), vec3f(q, alto), t);
        }
        let p3 = vec3f(hit_at, z);
        if (wall.info.z > 0.5 && hueco(along, z)) { continue; }     // se ve lo que hay detrás
        var s = Surface(wall.color.rgb, 0.0);       // sin material: color liso
        if (macizo) {
            let shift = vec2f(dot(r, T), y / focal) / max(abs(cross2(r, T)), 0.3);
            let uv = coral_parallax(codigo % 4u, vec2f(along, 1.0 - z), shift);
            var c = coral_color(codigo % 4u, uv, codigo / 4u) * 1.15;
            c *= 0.5 + 0.5 * smoothstep(0.0, 0.18, z);
            c *= 1.0 + 0.45 * smoothstep(alto - 0.06, alto, z) * step(alto, 0.99);
            s = Surface(c, 0.0);
        } else if (wall.info.x >= 0.0) {
            if (wall.info.y > 0.5) { along = distance(hit_at, wall.seg.zw); }  // puerta
            var shift = vec2f(dot(r, T), y / focal) / max(abs(cross2(r, T)), 0.2);
            if (wall.info.y > 0.5) { shift.x = -shift.x; }
            let uv2 = parallax(i32(wall.info.x), vec2f(along, 1.0 - z), shift);
            s = material(i32(wall.info.x), uv2, wall.color.rgb, max(0.0, log2(h.x * 64.0 / focal)));
        }
        let lit = s.color * wall.color.a / (1.0 + h.x * 0.12);
        prof = h.x;
        return mix(apply_effects(lit, p3, h.x), s.color, s.glow);
    }
'''


def cambiar(nombre, *pares, veces=1):
    texto = TEXTOS.setdefault(nombre, (AQUI / nombre).read_text(encoding="utf-8"))
    for viejo, nuevo in pares:
        if texto.count(viejo) != veces:
            raise SystemExit(f"{nombre}: esperaba {veces} de {viejo!r}; no se cambió nada")
        texto = texto.replace(viejo, nuevo)
    TEXTOS[nombre] = texto


def tras(ancla, nuevo):
    return ancla, ancla + nuevo


def main():
    if "data-height\", alto" in (AQUI / "svg_map.py").read_text(encoding="utf-8"):
        raise SystemExit("Ya está aplicado")
    cambiar("svg_map.py",
            tras("# (inicio, fin); no son paredes\n",
                 "    alto: list = field(default_factory=list)   # altura por segmento, 0..1\n"),
            tras("    segments, colors, materials = [], [], []\n", "    alturas = []\n"),
            ("def walk(el, matrix, color, material=None):", "def walk(el, matrix, color, material=None, alto=1.0):"),
            tras('material = el.get("data-material", material)\n',
                 '        alto = float(el.get("data-height", alto))\n'),
            tras("                    materials.append(material)\n",
                 "                    alturas.append(alto)\n"),
            ("walk(child, matrix, color, material)", "walk(child, matrix, color, material, alto)"),
            ("materials, sprites, cascadas)", "materials, sprites, cascadas, alturas)"))

    cambiar("gpu.py",
            tras("OVERLAY = 230\n",
                 '# data-material="coral_cerebro" (o "coral_cerebro_b" para el segundo color)\n'
                 'CORALES = {f"coral_{n}{s}": i + 4 * t for t, s in enumerate(("", "_b"))\n'
                 '           for i, n in enumerate(("cerebro", "estrella", "porites", "organo"))}\n'),
            ('"sprites.wgsl"))', '"sprites.wgsl", "corales.wgsl"))'),
            ("sorted(used - set(NAMES))", "sorted(used - set(NAMES) - set(CORALES))"),
            ("[[names.index(m) if m else -1, i in doors,",
             "[[-2 - CORALES[m] if m in CORALES else names.index(m) if m else -1, i in doors,"),
            ('.get(m, 0), 0]', '.get(m, 0), h]'),
            ("for i, m in enumerate(level.material)]",
             "for i, (m, h) in enumerate(zip(level.material, level.alto))]"))

    cambiar("shaders.wgsl")
    sh = TEXTOS["shaders.wgsl"]
    i = sh.find("    for (var capa = 0u;")
    j = sh.find("    let d = focal * 0.5 / max(abs(y), 0.5);")
    if not 0 <= i < j:
        raise SystemExit("shaders.wgsl: no encuentro el bucle de paredes; no se cambió nada")
    TEXTOS["shaders.wgsl"] = sh[:i] + BUCLE + sh[j:]

    linea = "        if (w.info.z > 0.5 && calado("
    cambiar("particulas.wgsl",
            (linea, "        if (z > w.info.w) { continue; }     // la pared no llega tan alto\n" + linea), veces=2)

    cambiar("enemigos.py",
            ("def toque_pared(level, p, q):", "def toque_pared(level, p, q, macizo=False):"),
            tras('getattr(level, "material", [None] * len(level.a))])\n',
                 '    if not macizo and getattr(level, "alto", None):     # vista y balas pasan sobre lo bajo\n'
                 '        m &= np.array(level.alto) >= 0.5\n'))
    choque = "toque_pared(level, self.pos, self.pos + paso + self.rumbo * 0.4)"
    for nombre in ("enemigos.py", "enemigo/ermitano/conducta.py", "enemigo/isopodo/conducta.py"):
        cambiar(nombre, (choque, choque[:-1] + ", True)"))

    linea = '                    e.set("data-material", "coral")\n'
    cambiar("partida.py", tras(linea, '''                elif azar.random() < 0.7:             # coral macizo
                    tipo, alto = azar.choice((("estrella", 0.35), ("porites", 0.45),
                                              ("cerebro", 0.65), ("organo", 1.0)))
                    e.set("data-material", f"coral_{tipo}{azar.choice(('', '_b'))}")
                    e.set("data-height", str(alto))
'''))

    for nombre, texto in TEXTOS.items():
        (AQUI / nombre).write_text(texto, encoding="utf-8")
    diseno()
    print("Listo:", ", ".join(TEXTOS))


def diseno():
    archivo = AQUI / "DISENO.md"
    doc = archivo.read_text(encoding="utf-8")
    for viejo, nuevo in (
        ("Materiales especiales:\n", """Paredes con altura: `data-height` de 0 a 1 (se hereda; por defecto 1). Por debajo de 0.5 la
vista y las balas pasan por encima (`toque_pared`); siguen bloqueando el paso. Los choques de
embestidas y rodadas usan `toque_pared(..., True)`.

Materiales especiales:
- `coral_cerebro`, `coral_estrella`, `coral_porites`, `coral_organo` (y `_b`): coral macizo
  procedural con paralaje (`corales.wgsl`). `partida.py` los reparte entre las piezas interiores.
"""),
        ("Todas las paredes miden lo mismo.", "Las paredes pueden ser más bajas que el techo."),
        ("z = 1 coral, 2 vacío.", "z = 1 coral, 2 vacío, w = altura. x ≤ -2 es coral macizo."),
        ("## 8. Diseño del juego", "- Hay 4 capas por columna: máximo 4 paredes en línea, también las bajas.\n\n## 8. Diseño del juego"),
        ("Columnas de distintas alturas.", "Columnas de distintas alturas (hecho: `data-height`)."),
    ):
        if viejo in doc:
            doc = doc.replace(viejo, nuevo, 1)
        else:
            print("DISENO.md: no encontré", repr(viejo[:50]))
    archivo.write_text(doc, encoding="utf-8")


if __name__ == "__main__":
    main()
