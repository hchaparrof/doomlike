"""Parche de un solo uso: conecta las armas articuladas a la partida.   python parche_armas.py
Comprueba todos los puntos de anclaje antes de escribir; si falta uno, no cambia nada."""
from pathlib import Path

AQUI = Path(__file__).parent

JUEGO = [
    ("from krill import Banco\n",
     "from krill import Banco\nfrom pase_arma import PaseArma\nfrom vista_arma import VistaArma\n"),
    ("        pase = PaseHud(self.renderer.device, self.renderer.fmt)\n",
     "        pase = PaseHud(self.renderer.device, self.renderer.fmt)\n"
     "        self.vista = VistaArma()\n"
     "        pase_arma = PaseArma(self.renderer.device, self.renderer.fmt)\n"),
    ("            pase.dibujar(target, self._hud())\n",
     "            if self.jugador.vida > 0 and not self.ganado:\n"
     "                piso = self.partida.piso.numero       # más hondo, más azul y oscuro\n"
     "                luz = tuple(np.interp(piso, (1, 5), par) for par in ((0.75, 0.2), (0.85, 0.3), (0.8, 0.45)))\n"
     "                pase_arma.dibujar(target, args[0], self.vista, self.last - self.start,\n"
     "                                  luz, self.renderer.agua)\n"
     "            pase.dibujar(target, self._hud())\n"),
    ('        if " " in self.keys:\n            c.atacar(self.pos, self.angle)\n',
     '        if " " in self.keys:\n'
     "            if c.atacar(self.pos, self.angle):\n"
     "                self.vista.disparar()\n"
     "            elif self.jugador.espera <= 0:        # sin munición\n"
     "                self.vista.vacio()\n"),
    ("        self._krill(dt)\n",
     "        self._krill(dt)\n        self._arma(dt, antes)\n"),
    ("    def _sprites(self):\n",
     '''    def _arma(self, dt, antes):
        """Anima el arma en pantalla y reparte sus sonidos y burbujas."""
        j, v = self.jugador, self.vista
        a = ARMAS[j.arma].municion
        cambia = v.nombre is not None and j.arma != (v.pedida or v.nombre)
        avance = float(np.linalg.norm(self.pos - antes))
        if avance > 0.5:                                   # teletransporte
            avance = 0.0
        giro = (self.angle - self.angulo_antes + np.pi) % (2 * np.pi) - np.pi
        self.angulo_antes = self.angle
        v.actualizar(dt, j.arma, j.municion[a] if a else None, avance, giro)
        if cambia:                                         # no se dispara mientras se cambia
            j.espera = max(j.espera, v.duracion(v.nombre, "guardar") + v.duracion(j.arma, "sacar"))
        for nombre in v.sonidos:
            self.audio.play(nombre)
        frente = np.array([np.cos(self.angle), np.sin(self.angle)])
        boca = self.pos + frente * 0.45 + np.array([-frente[1], frente[0]]) * 0.12
        for tipo, cantidad in v.mundo:
            self.renderer.particulas.emitir(tipo, boca, z=self.renderer.ojo - 0.08, cantidad=cantidad)
        v.sonidos.clear()
        v.mundo.clear()

    angulo_antes = 0.0

    def _sprites(self):
'''),
    ("                compilar_efectos()      # antes de que Game recargue los shaders\n",
     "                compilar_efectos()      # antes de que Game recargue los shaders\n"
     "                self.vista.recargar()\n"),
    ("        surf = self.hud.dibujar(",
     "        self.hud.mostrar_arma = not (self.vista.tiene(self.jugador.arma) or self.vista.modelo)\n"
     "        surf = self.hud.dibujar("),
    ("from armas import Combate, Jugador\n", "from armas import ARMAS, Combate, Jugador\n"),
]
HUD = [("        self.arma(jugador, t)\n",
        '        if getattr(self, "mostrar_arma", True):      # las migradas van en pase_arma.py\n'
        "            self.arma(jugador, t)\n")]
DOC = [("| `hud.py` | HUD 480×300 con pase wgpu propio |\n",
        "| `hud.py` | HUD 480×300 con pase wgpu propio |\n"
        "| `vista_arma.py`, `pase_arma.py`, `arma/` | Arma en primera persona; ver `DISENO_armas.md` |\n")]


def main():
    nuevos = {}
    for archivo, cambios in (("juego.py", JUEGO), ("hud.py", HUD), ("DISENO.md", DOC)):
        texto = (AQUI / archivo).read_text(encoding="utf-8")
        if "vista_arma" in texto or "mostrar_arma" in texto:
            raise SystemExit(f"{archivo} ya está parcheado")
        for viejo, nuevo in cambios:
            if texto.count(viejo) != 1:
                raise SystemExit(f"{archivo}: no encuentro (una sola vez) {viejo.strip()!r}. No cambié nada.")
            texto = texto.replace(viejo, nuevo)
        nuevos[archivo] = texto
    for archivo, texto in nuevos.items():
        (AQUI / archivo).write_text(texto, encoding="utf-8")
    print("Listo. Prueba con: python jugar.py")


if __name__ == "__main__":
    main()
