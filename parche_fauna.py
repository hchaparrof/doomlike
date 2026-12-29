"""Conecta la nueva fauna con armas.py y juego.py. Ejecutar una vez en la raíz (deja .bak)."""
import re
from pathlib import Path

ARCHIVOS = {}


def cambiar(archivo, desde, nuevo, hasta=None):
    s = ARCHIVOS.setdefault(archivo, Path(archivo).read_text(encoding="utf-8"))
    patron = lambda t: r"\s+".join(map(re.escape, t.split()))
    p = patron(desde) + (r".*?(?=" + patron(hasta) + ")" if hasta else "")
    hallados = list(re.finditer(p, s, re.S))
    if len(hallados) != 1:
        raise SystemExit(f"{archivo}: no encontré (una sola vez) «{desde}». No se cambió nada.")
    m = hallados[0]
    ARCHIVOS[archivo] = s[:m.start()] + nuevo + s[m.end():]


A, J = "armas.py", "juego.py"
# Lado blindado: se sabe de qué lado pasa el disparo
cambiar(A, "def _dano(self, e, d):", '''def _lado(self, e, origen, direccion, d):
        """Daño reducido si el impacto cae en el lado blindado (izquierda en pantalla)."""
        v = e.pos - origen
        if direccion[0] * v[1] - direccion[1] * v[0] > 0.05:
            return max(1, int(d * e.t.blindaje))
        return d

    def _dano(self, e, d):''')
cambiar(A, "self._dano(blanco, a.dano)", "self._dano(blanco, self._lado(blanco, pos, fin - pos, a.dano))")
cambiar(A, 'if e.estado == "dormido" and self.malla', 'if e.estado == "dormido" and not e.t.emboscada and self.malla')
cambiar(A, "e.t.dano, False))", "e.dano, False))")
cambiar(A, "for e in self.enemigos: e.actualizar(dt, self.level, self.malla, pos, j.danar, self._disparo_enemigo)",
        '''for e in self.enemigos:
                dormia = e.estado == "dormido"
                e.actualizar(dt, self.level, self.malla, pos, j.danar, self._disparo_enemigo)
                if dormia and e.t.alarma and e.estado != "dormido":
                    for otro in self.enemigos:
                        if otro.estado == "dormido" and not otro.t.emboscada:
                            otro.estado = "persigue"
                    self.eventos.append(("dolor", e.pos.copy()))''')

cambiar(J, "from enemigos import TIPOS, Enemigo", "from enemigos import ESTADOS, FAUNA, UNICOS, Enemigo")
cambiar(J, 'ESTADOS = ["quieto", "ataca", "dolor", "muerto"]', "")
cambiar(J, "def poblar(", '''def poblar(tipo_sala, puntos, piso, entrada, rng, odio=0):
    if tipo_sala not in CON_ENEMIGOS or not puntos:
        return []
    rango = min(2, (piso - 1) // 2 + odio)
    if tipo_sala == "jefe":
        return [Enemigo("jefe", max(puntos, key=lambda p: np.linalg.norm(p - entrada)), rango)]
    enemigos, usados = [], set()
    for p in (p for p in puntos if np.linalg.norm(p - entrada) > 2.5):
        fauna = {t: n for t, n in FAUNA[piso].items() if t not in usados}
        tipo = rng.choices(list(fauna), list(fauna.values()))[0]
        if tipo in UNICOS:
            usados.add(tipo)
        enemigos.append(Enemigo(tipo, p, rango))
    return enemigos


''', hasta="def sprite(")
cambiar(J, 'nombres = [f"{t}_{e}" for t in TIPOS for e in ESTADOS] + EXTRAS',
        'nombres = sorted({f"{e.tipo}{e.rango}_{s}" for e in enemigos for s in ESTADOS}) + EXTRAS')
cambiar(J, 'e.sprite = sprite(f"{e.tipo}_quieto", e.pos, e.t.alto)', "e.sprite = sprite(e.imagen(), e.pos, e.t.alto)")
cambiar(J, 'estado = e.estado if e.estado in ("ataca", "dolor", "muerto") else "quieto"', "")
cambiar(J, 'name=f"{e.tipo}_{estado}"', "name=e.imagen()")

for nombre, texto in ARCHIVOS.items():
    r = Path(nombre)
    Path(nombre + ".bak").write_bytes(r.read_bytes())
    r.write_text(texto, encoding="utf-8")
print("Listo:", ", ".join(ARCHIVOS))
