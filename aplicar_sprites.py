"""Ejecutar UNA vez, después de aplicar_materiales.py: python aplicar_sprites.py"""
from pathlib import Path

CAMBIOS = {
"svg_map.py": [
("    material: list       # por segmento: nombre de textura o None\n",
 "    material: list       # por segmento: nombre de textura o None\n    sprites: list        # dict: name, pos, width, height, z, glow\n"),
("    segments, colors, materials = [], [], []\n",
 "    segments, colors, materials = [], [], []\n    sprites = []\n"),
('        if kind == "portal":\n',
 '''        if kind == "sprite":
            height = float(el.get("data-height", 0.8))    # metros
            sprites.append(dict(
                name=el.get("data-sprite", "barril"),
                pos=world((float(el.get("cx", 0)), float(el.get("cy", 0)))),
                height=height, width=float(el.get("data-width", height)),
                z=float(el.get("data-z", 0)), glow=float(el.get("data-glow", 0))))
            return
        if kind == "portal":
'''),
("doors, zones, portals, materials)\n", "doors, zones, portals, materials, sprites)\n"),
],
"gpu.py": [
('"materials.wgsl", "effects.wgsl"))', '"materials.wgsl", "effects.wgsl", "sprites.wgsl"))'),
("from textures import", "from sprites import SIZE, atlas as sprite_atlas, sprite_data\nfrom textures import"),
("        self.cache = {}\n        self.compile()\n",
 "        self.cache, self.sprite_buffers = {}, {}\n        self.compile()\n"),
("        return self.group(self.paint, {\n",
 '''        images = sprite_atlas(level)
        sprite_tex = self.make_texture((SIZE, SIZE), "rgba8unorm", len(images))
        self.write(sprite_tex, images)
        if id(level) not in self.sprite_buffers:
            usage = wgpu.BufferUsage.STORAGE | wgpu.BufferUsage.COPY_DST
            self.sprite_buffers[id(level)] = self.device.create_buffer(
                size=sprite_data(level).nbytes, usage=usage)

        return self.group(self.paint, {
'''),
("9: self.overlay.create_view()})",
 '''9: self.overlay.create_view(),
            10: self.sprite_buffers[id(level)],
            11: sprite_tex.create_view(dimension="2d-array")})'''),
("        encoder = self.device.create_command_encoder()\n",
 "        queue.write_buffer(self.sprite_buffers[id(level)], 0, sprite_data(level))\n\n        encoder = self.device.create_command_encoder()\n"),
],
"shaders.wgsl": [
("var color = scene(pos.xy);", "var color = draw_sprites(pos.xy, scene(pos.xy));"),
],
}

EJEMPLOS = {
    "maps/nivel1.svg": [("barril", 320, 410, 0.7, 0), ("lampara", 400, 330, 0.9, 0.8)],
    "maps/nivel2.svg": [("planta", 300, 380, 0.7, 0), ("lampara", 800, 416, 0.9, 0.8)],
}

# Primero se comprueba todo; solo se escribe si todo encaja
nuevos = {}
for nombre, lista in EJEMPLOS.items():
    mapa = Path(nombre)
    if mapa.exists():
        marcas = "".join(
            f'  <circle class="sprite" data-sprite="{s}" cx="{x}" cy="{y}" r="8" '
            f'data-height="{h}" data-glow="{g}"/>\n' for s, x, y, h, g in lista)
        texto = mapa.read_text(encoding="utf-8")
        cola = texto.rindex("</svg>")
        nuevos[nombre] = texto[:cola] + marcas + texto[cola:]
        print("hice algo")
    else:
        print("no encontre ejemplos")
for nombre, texto in nuevos.items():
    Path(nombre).write_text(texto, encoding="utf-8")
for nombre, pares in CAMBIOS.items():
    texto = Path(nombre).read_text(encoding="utf-8")
    for viejo, nuevo in pares:
        if texto.count(viejo) != 1:
            raise SystemExit(f"No se cambió nada. En {nombre} no encontré: {viejo!r}")
        texto = texto.replace(viejo, nuevo)
    nuevos[nombre] = texto


print("Sprites aplicados")
