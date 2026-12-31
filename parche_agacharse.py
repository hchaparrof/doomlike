"""Agacharse (Ctrl o V), con cobertura.   python parche_agacharse.py
Una sola vez, después de parche_corales.py."""
from pathlib import Path

AQUI = Path(__file__).parent

# archivo: [(texto viejo, texto nuevo, veces que debe aparecer)]
CAMBIOS = {
    "shaders.wgsl": [
        ("agua: f32, r0: f32,", "agua: f32, ojo: f32,", 1),
        ("0.5 - y * h.x / focal", "u.ojo - y * h.x / focal", 1),
        ("(0.5 - alto) * focal / y", "(u.ojo - alto) * focal / y", 1),
        ("let d = focal * 0.5 / max(abs(y), 0.5);",
         "let d = focal * select(1.0 - u.ojo, u.ojo, y > 0.0) / max(abs(y), 0.5);", 1),
        ("d * (1.0 + 2.0 * hondo) * ray", "d * (1.0 + hondo / u.ojo) * ray", 1),
    ],
    "sprites.wgsl": [("let z = 0.5 - y * depth / focal;", "let z = u.ojo - y * depth / focal;", 1)],
    "effects.wgsl": [
        ("nivel > 0.5", "nivel > u.ojo", 1),
        ("(0.5 - nivel) / (0.5 - p.z)", "(u.ojo - nivel) / (u.ojo - p.z)", 1),
    ],
    "particulas.wgsl": [
        ("agua: f32, r1: f32,", "agua: f32, ojo: f32,", 1),
        ("(0.5 - p.z) * k", "(u.ojo - p.z) * k", 1),
        ("0.5 - (pix.y", "u.ojo - (pix.y", 1),
        ("0.5 - (v.pos.y", "u.ojo - (v.pos.y", 2),
        ("0.5 - (c.pos.y", "u.ojo - (c.pos.y", 1),
    ],
    "particulas.py": [
        ("self.agua = 0.25", "self.ojo = 0.5\n        self.agua = 0.25", 1),
        ("0, 0, self.agua, 0]", "0, 0, self.agua, self.ojo]", 1),
    ],
    "gpu.py": [
        ("self.agua, 0, 0, 0], np.float32)", "self.agua, self.ojo, 0, 0], np.float32)", 1),
        ("        self.particulas.agua = self.agua\n",
         "        self.particulas.agua = self.agua\n        self.particulas.ojo = self.ojo\n", 1),
        ("math.tan(fov / 2)\n", "math.tan(fov / 2)\n        self.ojo = 0.5          # altura de la cámara\n", 1),
    ],
    "enemigos.py": [
        ("CELDA = 0.25\n", "CELDA = 0.25\nALTURA_OJO = 0.5        # la fija main.py: lo que sea más bajo no tapa\n", 1),
        ("np.array(level.alto) >= 0.5", "np.array(level.alto) >= ALTURA_OJO", 1),
    ],
    "main.py": [
        ("from audio import Audio\n", "import enemigos\nfrom audio import Audio\n", 1),
        ("        self.keys, self.minimap = set(), True\n",
         "        self.keys, self.minimap = set(), True\n        self.ojo = 0.5\n", 1),
        ("        if step.any():\n",
         '        meta = 0.3 if down("control", "v") else 0.5          # agacharse\n'
         "        self.ojo += min(max(meta - self.ojo, -1.5 * dt), 1.5 * dt)\n"
         "        self.renderer.ojo = enemigos.ALTURA_OJO = self.ojo\n"
         "        if step.any():\n", 1),
        ("np.linalg.norm(step) * 3 * dt)", "np.linalg.norm(step) * (3 if self.ojo > 0.4 else 1.6) * dt)", 1),
    ],
}

DISENO = (
    ("cámara en 0.5.", "cámara en 0.5 (0.3 agachado, `renderer.ojo`)."),
    ("Por debajo de 0.5 la", "Por debajo de la altura del ojo la"),
    ("Por encima de 0.5 la cámara queda sumergida.", "Por encima del ojo la cámara queda sumergida."),
    ("Controles: `WASD`/flechas,", "Controles: `WASD`/flechas, `Ctrl` o `V` agacharse (más lento; da cobertura),"),
)


def main():
    listos = {}
    for nombre, cambios in CAMBIOS.items():
        texto = (AQUI / nombre).read_text(encoding="utf-8")
        for viejo, nuevo, veces in cambios:
            if texto.count(viejo) != veces:
                raise SystemExit(f"{nombre}: esperaba {veces} de {viejo!r}; no se cambió nada")
            texto = texto.replace(viejo, nuevo)
        listos[nombre] = texto
    for nombre, texto in listos.items():
        (AQUI / nombre).write_text(texto, encoding="utf-8")
    archivo = AQUI / "DISENO.md"
    doc = archivo.read_text(encoding="utf-8")
    for viejo, nuevo in DISENO:
        if viejo in doc:
            doc = doc.replace(viejo, nuevo, 1)
        else:
            print("DISENO.md: no encontré", repr(viejo))
    archivo.write_text(doc, encoding="utf-8")
    print("Listo")


if __name__ == "__main__":
    main()
