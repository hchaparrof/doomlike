"""Conecta los enemigos articulados. Ejecutar una vez en la raíz (deja .bak).
Si algo no coincide con tu código, no escribe nada."""
import re
from pathlib import Path

A = {}


def cambiar(archivo, patron, nuevo, veces=1):
    s = A.setdefault(archivo, Path(archivo).read_text(encoding="utf-8"))
    s, n = re.subn(patron, lambda m: nuevo, s, flags=re.S)
    if n != veces if veces else n == 0:
        raise SystemExit(f"{archivo}: no coincide «{patron}». No se cambió nada.")
    A[archivo] = s


e = re.escape
B, N, J = "bestiario.py", "enemigos.py", "juego.py"
cambiar(B, r'"cangrejo": Tipo\(.*?(?="ermitano": Tipo)', "")
cambiar(B, r"\bcangrejo=\d+,?[ \t]*", "", veces=0)
A[B] += '''

# Cada carpeta enemigo/<nombre>/ficha.json se registra sola
for _f in sorted((Path(__file__).parent / "enemigo").glob("*/ficha.json")):
    _d = json.loads(_f.read_text(encoding="utf-8"))
    _n, _pisos = _f.parent.name, _d.pop("pisos")
    COSTE[_n] = _d.pop("coste")
    _d["voz"] = tuple(_d["voz"])
    TIPOS[_n] = Tipo(**_d)
    for _p, _peso in _pisos.items():
        FAUNA[int(_p)][_n] = _peso
'''
cambiar(B, e("from dataclasses import"), "import json\nfrom pathlib import Path\nfrom dataclasses import")

cambiar(N, e("meta = self.pos - donde if movido > 1e-4 and not self.t.huye else jugador - self.pos"),
        "meta = self._mirar(donde, movido, jugador)")
cambiar(N, e("destino = malla.siguiente(self.pos, huir)"), "destino = self._destino(malla, jugador, huir)")
cambiar(N, e("    def herir(self, dano):"), '''    # ---------- puntos que cada enemigo puede redefinir ----------
    def imagenes(self):
        return set(nombres(self.tipo, self.rango))

    def _mirar(self, donde, movido, jugador):
        return self.pos - donde if movido > 1e-4 and not self.t.huye else jugador - self.pos

    def _destino(self, malla, jugador, huir):
        return malla.siguiente(self.pos, huir)

    def por_la_pinza(self, origen, direccion):
        u = direccion / np.linalg.norm(direccion)
        pinza = np.array([-self.rumbo[1], self.rumbo[0]])
        desvio = origen + u * ((self.pos - origen) @ u) - self.pos
        return desvio @ pinza > 0.05 or -u @ pinza > 0.7

    def blindar(self, origen, direccion, d):
        return max(1, int(d * self.t.blindaje)) if self.por_la_pinza(origen, direccion) else d

    def herir(self, dano):''')

cambiar("armas.py", r"    def _lado\(self.*?(?=    def _dano)", "")
cambiar("armas.py", e("self._lado(blanco, pos, fin - pos, a.dano)"), "blanco.blindar(pos, fin - pos, a.dano)")

cambiar(J, e("from enemigos import Enemigo, nombres"), "from marioneta import crear")
cambiar(J, e("[Enemigo(t, p, rango) for"), "[crear(t, p, rango) for")
cambiar(J, e("for n in nombres(e.tipo, e.rango)}"), "for n in e.imagenes()}")

cambiar("sprites.py", e('    folder = Path(__file__).parent / "textures" / "sprites"'),
        '''    if ":" in name:                     # parte de un enemigo articulado
        from marioneta import imagen
        return imagen(name)
    folder = Path(__file__).parent / "textures" / "sprites"''')
cambiar("sprites.py", e('names.index(s["name"]), s["glow"], s["z"], 0]'),
        'names.index(s["name"]) + 1024 * s.get("material", 0), s["glow"], s["z"], s.get("giro", 0.0)]')
cambiar("ver_enemigos.py", e("enumerate(TIPOS):"),
        'enumerate(n for n in TIPOS if not (Path(__file__).parent / "enemigo" / n).exists()):')
A["ver_enemigos.py"] = A["ver_enemigos.py"].replace("import math\n", "import math\nfrom pathlib import Path\n")

A["DISENO.md"] = Path("DISENO.md").read_text(encoding="utf-8") + """
## 10. Enemigos articulados
- Cada uno en `enemigo/<nombre>/`: `ficha.json` (cifras, voz, coste, pisos), `cuerpo.json` (partes),
  `animaciones.json`, `partes/*.svg|png` (64x64, gris claro) y `conducta.py` (opcional).
- `marioneta.py` es la base común. Una animación o pista que falte deja la pose de reposo o `quieto`.
- Cada parte es un sprite con posición propia: el paralaje y el orden salen de la profundidad real.
- `material` 1: mapa de normales automático y brillo (`sprites.wgsl`).
- Cangrejo (propuesto, sin decidir): pellizco y mazazo, rodeo lateral y pinza grande rompible.
- Los demás enemigos siguen con `arte.py` hasta migrarlos.
"""

for nombre, texto in A.items():
    r = Path(nombre)
    Path(nombre + ".bak").write_bytes(r.read_bytes())
    r.write_text(texto, encoding="utf-8")
print("Listo:", ", ".join(A))
