"""Ejecutar UNA vez en la carpeta del proyecto: python aplicar_materiales.py"""
from pathlib import Path

CAMBIOS = {
"svg_map.py": [
("    portals: list        # dict: pos, radius, target, dest, angle\n",
 "    portals: list        # dict: pos, radius, target, dest, angle\n    material: list       # por segmento: nombre de textura o None\n"),
("    segments, colors = [], []\n", "    segments, colors, materials = [], [], []\n"),
("    def walk(el, matrix, color):\n", "    def walk(el, matrix, color, material=None):\n"),
("        color = get_color(el, color)\n",
 '        color = get_color(el, color)\n        material = el.get("data-material", material)\n'),
("                    colors.append(color)\n",
 "                    colors.append(color)\n                    materials.append(material)\n"),
("            walk(child, matrix, color)\n", "            walk(child, matrix, color, material)\n"),
("doors, zones, portals)\n", "doors, zones, portals, materials)\n"),
],
"gpu.py": [
('("shaders.wgsl", "effects.wgsl"))', '("shaders.wgsl", "materials.wgsl", "effects.wgsl"))'),
("size=MAX_WALLS * 32,", "size=MAX_WALLS * 48,"),
("    def build(self, level):\n",
 '''    def names(self, level):
        """Texturas del nivel: las fijas más las que pidan zonas y paredes."""
        used = {n for z in level.zones for n in z[1:]} | set(filter(None, level.material))
        return NAMES + sorted(used - set(NAMES))

    def build(self, level):
'''),
("        names = NAMES + sorted({n for z in level.zones for n in z[1:]} - set(NAMES))\n",
 "        names = self.names(level)\n"),
("        if len(walls) > MAX_WALLS:\n",
 '''        names, doors = self.names(level), set(level.doors)
        info = np.array([[names.index(m) if m else -1, i in doors, 0, 0]
                         for i, m in enumerate(level.material)], np.float32)
        walls = np.hstack([walls, np.repeat(info, 4, axis=0)]).astype(np.float32)
        if len(walls) > MAX_WALLS:
'''),
],
"shaders.wgsl": [
("struct Wall { seg: vec4f, color: vec4f }", "struct Wall { seg: vec4f, color: vec4f, info: vec4f }"),
("""        let c = walls[u32(h.y)].color;
        let hit_at = u.pos + h.x * ray_for(pixel.x);
        let p3 = vec3f(hit_at, 0.5 - y * h.x / focal);
        return apply_effects(c.rgb * c.a / (1.0 + h.x * 0.12), p3, h.x);
""",
"""        let wall = walls[u32(h.y)];
        let hit_at = u.pos + h.x * ray_for(pixel.x);
        let p3 = vec3f(hit_at, 0.5 - y * h.x / focal);
        var s = Surface(wall.color.rgb, 0.0);               // sin material: color liso
        if (wall.info.x >= 0.0) {
            var along = dot(hit_at, normalize(wall.seg.zw - wall.seg.xy));
            if (wall.info.y > 0.5) { along = distance(hit_at, wall.seg.zw); }  // puerta
            s = material(i32(wall.info.x), vec2f(along, 1.0 - p3.z), wall.color.rgb,
                         max(0.0, log2(h.x * 64.0 / focal)));
        }
        let lit = s.color * wall.color.a / (1.0 + h.x * 0.12);
        return mix(apply_effects(lit, p3, h.x), s.color, s.glow);
"""),
("    let light = textureSampleLevel(detail, sharp, p, layer, lod).r * 255.0 / 128.0;\n", ""),
("""    let base = textureSampleLevel(tint, soft, uv, 0.0).rgb * light / (1.0 + d * 0.12);
    return apply_effects(base, vec3f(p, select(1.0, 0.0, y > 0.0)), d);
""",
"""    let s = material(layer, p, textureSampleLevel(tint, soft, uv, 0.0).rgb, lod);
    let lit = s.color / (1.0 + d * 0.12);
    return mix(apply_effects(lit, vec3f(p, select(1.0, 0.0, y > 0.0)), d), s.color, s.glow);
"""),
],
}

# Primero se comprueba todo; solo se escribe si todo encaja
nuevos = {}
for nombre, pares in CAMBIOS.items():
    texto = Path(nombre).read_text(encoding="utf-8")
    for viejo, nuevo in pares:
        if texto.count(viejo) != 1:
            raise SystemExit(f"No se cambió nada. En {nombre} no encontré: {viejo!r}")
        texto = texto.replace(viejo, nuevo)
    nuevos[nombre] = texto
for nombre, texto in nuevos.items():
    Path(nombre).write_text(texto, encoding="utf-8")
print("Materiales aplicados")
