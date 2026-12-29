"""TEMPORAL, para probar.  python invencible.py [piso 1-5] [semilla]
No modifica nada: para jugar normal usa jugar.py, y borra este archivo cuando quieras."""
import sys

import armas
import jugar
import partida

piso = int(sys.argv[1]) if len(sys.argv) > 1 else 1


def danar(self, d):
    self.golpeado = 0.3         # se ve el golpe, pero no quita vida
    self.municion.update(balas=99, cartuchos=40, cargas=10)


def empezar(self, seed):
    self.seed = seed
    self.llaves, self.visitadas = set(), set()
    self.generar_piso(piso)


armas.Jugador.danar = danar
partida.Partida.__init__ = empezar
sys.argv = [sys.argv[0], *sys.argv[2:]]
jugar.main()
