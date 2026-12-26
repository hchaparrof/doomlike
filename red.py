"""Red de salas de cada piso. Lógica pura: no sabe de SVG, pygame ni GPU.

    python red.py [semilla]     # imprime los pisos en texto
"""
import random
import sys
from collections import deque
from dataclasses import dataclass, field

import numpy as np

DIRS = {"N": (0, -1), "S": (0, 1), "O": (-1, 0), "E": (1, 0)}   # y crece hacia abajo
OPUESTA = {"N": "S", "S": "N", "O": "E", "E": "O"}
SALAS_POR_PISO = [7, 9, 10, 12, 14]
BUCLES = 0.25           # fracción de vecinos sin conectar que se conectan de más


@dataclass
class Sala:
    id: int
    celda: tuple
    tipo: str = "combate"
    puertas: dict = field(default_factory=dict)     # "N" -> id de la sala vecina


@dataclass
class Piso:
    numero: int
    salas: list
    inicio: int = 0
    salida: int = 0

    def distancias(self, desde):
        d, cola = {desde: 0}, deque([desde])
        while cola:
            i = cola.popleft()
            for j in self.salas[i].puertas.values():
                if j not in d:
                    d[j] = d[i] + 1
                    cola.append(j)
        return d


def _direccion(a, b):
    delta = (b[0] - a[0], b[1] - a[1])
    return next((k for k, v in DIRS.items() if v == delta), None)


def _unir(a, b):
    k = _direccion(a.celda, b.celda)
    a.puertas[k] = b.id
    b.puertas[OPUESTA[k]] = a.id


def _crecer(n, rng):
    """Árbol sobre una rejilla: siempre conexo y con ramas."""
    salas, usadas = [Sala(0, (0, 0))], {(0, 0): 0}
    while len(salas) < n:
        padre = rng.choice(salas)
        dx, dy = rng.choice(list(DIRS.values()))
        celda = (padre.celda[0] + dx, padre.celda[1] + dy)
        if celda in usadas:
            continue
        vecinas = sum((celda[0] + x, celda[1] + y) in usadas for x, y in DIRS.values())
        if vecinas > 1 and rng.random() < 0.8:      # evita bloques macizos
            continue
        nueva = Sala(len(salas), celda)
        usadas[celda] = nueva.id
        salas.append(nueva)
        _unir(padre, nueva)
    return salas


def pagerank(piso, calor=None, d=0.85):
    """calor: {id: peso} sesga el salto aleatorio (para el PageRank dinámico)."""
    n = len(piso.salas)
    salto = np.ones(n)
    for i, c in (calor or {}).items():
        salto[i] += c
    salto /= salto.sum()
    m = np.zeros((n, n))
    for s in piso.salas:
        for j in s.puertas.values():
            m[j, s.id] = 1 / len(s.puertas)
    r = salto.copy()
    for _ in range(60):
        r = d * m @ r + (1 - d) * salto
    return r


def crear_piso(numero, n, seed, ultimo=False):
    rng = random.Random(f"{seed}-piso{numero}")
    piso = Piso(numero, _crecer(n, rng))
    salas = piso.salas

    # La salida es el callejón más lejano: cerrarla no bloquea nada más
    dist = piso.distancias(0)
    hojas = [s for s in salas[1:] if len(s.puertas) == 1]
    salida = max(hojas, key=lambda s: dist[s.id])
    piso.salida = salida.id

    # Bucles (nunca hacia la salida)
    celdas = {s.celda: s for s in salas}
    for s in salas:
        for k in ("S", "E"):
            otra = celdas.get((s.celda[0] + DIRS[k][0], s.celda[1] + DIRS[k][1]))
            if (otra and k not in s.puertas and salida not in (s, otra)
                    and rng.random() < BUCLES):
                _unir(s, otra)

    salas[0].tipo = "inicio"
    salida.tipo = "jefe" if ultimo else "salida"
    libres = [s for s in salas if s.tipo == "combate"]

    def tomar(tipo, puntaje):
        # prefiere callejones sin salida
        s = max(libres, key=lambda s: (len(s.puertas) == 1, puntaje(s), rng.random()))
        s.tipo = tipo
        libres.remove(s)

    lejos = piso.distancias(salida.id)
    tomar("llave", lambda s: lejos[s.id] + dist[s.id])   # obliga a desviarse
    tomar("tesoro", lambda s: dist[s.id])
    rango = pagerank(piso)
    s = max(libres, key=lambda s: rango[s.id])           # el santuario, en un cruce
    s.tipo = "santuario"
    return piso


def crear_partida(seed, tamanos=SALAS_POR_PISO):
    return [crear_piso(i + 1, n, seed, i == len(tamanos) - 1) for i, n in enumerate(tamanos)]


def texto(piso):
    letra = dict(inicio="I", combate="c", tesoro="T", llave="L", santuario="S",
                 salida="X", jefe="J")
    celdas = {s.celda: s for s in piso.salas}
    xs, ys = [c[0] for c in celdas], [c[1] for c in celdas]
    filas = []
    for y in range(min(ys), max(ys) + 1):
        sala, abajo = "", ""
        for x in range(min(xs), max(xs) + 1):
            s = celdas.get((x, y))
            sala += (letra[s.tipo] if s else " ") + ("--" if s and "E" in s.puertas else "  ")
            abajo += ("|" if s and "S" in s.puertas else " ") + "  "
        filas += [sala.rstrip(), abajo.rstrip()]
    return "\n".join(filas).rstrip()


if __name__ == "__main__":
    seed = int(sys.argv[1]) if len(sys.argv) > 1 else random.randrange(10**6)
    print("Semilla:", seed)
    for p in crear_partida(seed):
        print(f"\nPiso {p.numero} ({len(p.salas)} salas)\n{texto(p)}")
