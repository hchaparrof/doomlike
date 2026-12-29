"""Red de salas de cada piso. Lógica pura: no sabe de SVG, pygame ni GPU.

    python red.py [semilla]     # imprime los pisos en texto
"""
import random
import sys
from collections import deque
from dataclasses import dataclass, field

import numpy as np

from algoritmos import ALGORITMOS

DIRS = {"N": (0, -1), "S": (0, 1), "O": (-1, 0), "E": (1, 0)}   # y crece hacia abajo
OPUESTA = {"N": "S", "S": "N", "O": "E", "E": "O"}
SALAS_POR_PISO = [7, 9, 10, 12, 14]
ALGORITMO = "ramas"     # ver algoritmos.py; pruébalos con: python ver_red.py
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


def _unir(a, b):
    k = next(k for k, v in DIRS.items() if v == (b.celda[0] - a.celda[0], b.celda[1] - a.celda[1]))
    a.puertas[k] = b.id
    b.puertas[OPUESTA[k]] = a.id


def trazar(numero, n, rng, algoritmo, bucles):
    """Trazado del algoritmo -> Piso, con 'bucles' de vecinos sueltos conectados."""
    t = ALGORITMOS[algoritmo](n, rng)
    ids = {c: i for i, c in enumerate(t.celdas)}
    salas = [Sala(i, c) for c, i in ids.items()]
    for arista in t.aristas:
        a, b = sorted(ids[c] for c in arista)
        _unir(salas[a], salas[b])
    for s in salas:
        for k in ("S", "E"):
            j = ids.get((s.celda[0] + DIRS[k][0], s.celda[1] + DIRS[k][1]))
            if j is not None and k not in s.puertas and rng.random() < bucles:
                _unir(s, salas[j])
    return Piso(numero, salas)


def sin_cortar(piso, i):
    """¿Se puede cerrar la sala i sin aislar a las demás?"""
    vistas, cola = {0, i}, [0]
    while cola:
        for j in piso.salas[cola.pop()].puertas.values():
            if j not in vistas:
                vistas.add(j)
                cola.append(j)
    return len(vistas) == len(piso.salas)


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


def crear_piso(numero, n, seed, ultimo=False, algoritmo=None, bucles=None):
    rng = random.Random(f"{seed}-piso{numero}")
    piso = trazar(numero, n, rng, algoritmo or ALGORITMO, BUCLES if bucles is None else bucles)
    salas = piso.salas

    # Salida: lejana, con una puerta libre para la escalera y que cerrarla no aísle nada.
    # Se prefieren los callejones.
    dist = piso.distancias(0)
    orden = sorted(salas[1:], key=lambda s: (len(s.puertas) == 1, dist[s.id]), reverse=True)
    salida = next(s for s in orden if len(s.puertas) < 4 and sin_cortar(piso, s.id))
    piso.salida = salida.id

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
