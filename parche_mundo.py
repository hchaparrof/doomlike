"""Mapas por piezas y recorte por distancia.   python parche_mundo.py   (una vez, tras parche_objetos.py)"""
from pathlib import Path

AQUI = Path(__file__).parent

# archivo: [(texto viejo, texto nuevo)]
CAMBIOS = {
    "world.py": [
        ("level = load_level(path)\n",
         'level = mundo.cargar(path) if path.suffix == ".json" else load_level(path)\n'),
        ("from svg_map import load_level\n", "import mundo\nfrom svg_map import load_level\n"),
    ],
    "gpu.py": [
        ("atlas as sprite_atlas, sprite_data\n", "atlas as sprite_atlas, sprite_data, LEJOS\n"),
        ("        if len(walls) > MAX_WALLS:\n",
         "        medio, radio = (level.a + level.b) / 2, np.linalg.norm(level.b - level.a, axis=1) / 2\n"
         "        walls = walls[np.repeat(np.linalg.norm(medio - pos, axis=1) - radio < LEJOS, 4)]\n"
         "        if not len(walls):\n"
         "            walls = np.zeros((4, 12), np.float32)\n"
         "        if len(walls) > MAX_WALLS:\n"),
    ],
    "sprites.py": [
        ("SIZE = 64\n", "SIZE = 64\nLEJOS = 28.0        # metros: más allá no se manda a la GPU\n"),
        ('sorted(sprites, key=lambda s: -np.linalg.norm(s["pos"] - viewer))',
         'sorted((s for s in sprites if s["height"] > 0 and np.linalg.norm(s["pos"] - viewer) < LEJOS),\n'
         '                         key=lambda s: -np.linalg.norm(s["pos"] - viewer))'),
        ("    return np.array(rows or [[0] * 8], np.float32)",
         "    if viewer is not None:          # relleno: el shader corta en la primera capa negativa\n"
         "        rows += [[0, 0, 0, 0, -1, 0, 0, 0]] * (max(len(level.sprites), 1) - len(rows))\n"
         "    return np.array(rows or [[0] * 8], np.float32)"),
    ],
    "sprites.wgsl": [
        ("let s = sprite_list[i];\n", "let s = sprite_list[i];\n        if (s.layer < 0.0) { break; }\n"),
    ],
}


def main():
    listos = {}
    for nombre, cambios in CAMBIOS.items():
        texto = (AQUI / nombre).read_text(encoding="utf-8")
        for viejo, nuevo in cambios:
            if texto.count(viejo) != 1:
                raise SystemExit(f"{nombre}: no encuentro un único {viejo!r}; no se cambió nada")
            texto = texto.replace(viejo, nuevo)
        listos[nombre] = texto
    for nombre, texto in listos.items():
        (AQUI / nombre).write_text(texto, encoding="utf-8")
    archivo = AQUI / "DISENO.md"
    doc = archivo.read_text(encoding="utf-8")
    for viejo, nuevo in (
        ("## 4. Pisos y salas", """### Mundo por piezas (`mundo.py`, `maps/mundo/`)
- En prueba, como alternativa al mapa aleatorio. `mundo.json`: rejilla de piezas SVG de 12 m;
  `.` vacío, `@90` gira. El muro exterior se añade solo donde no hay vecina.
- Cada SVG se parsea una vez al arrancar y se une en un solo `Level`; no se carga nada al andar.
- La GPU recibe paredes y sprites a menos de 28 m (`LEJOS`). Máximo unos 200 m de lado.
- Se prueba con `main.py` (sin enemigos ni HUD): la malla de navegación no está hecha para mapas grandes.

## 4. Pisos y salas"""),
        ("### Abierto\n", "### Abierto\n- Roguelike o mapa diseñado por piezas.\n"),
    ):
        if viejo in doc:
            doc = doc.replace(viejo, nuevo, 1)
        else:
            print("DISENO.md: no encontré", repr(viejo))
    archivo.write_text(doc, encoding="utf-8")
    print("Listo")


if __name__ == "__main__":
    main()
