"""Odio: puntos por sala que se convierten en criaturas. Lógica pura."""
import math
import random

from bestiario import COSTE, FAUNA, UNICOS

# (a, b): odio total de cada piso, se sortea al crearlo
ODIO_PISO = {1: (8, 14), 2: (14, 22), 3: (22, 32), 4: (32, 44), 5: (44, 60)}
POR_MUERTE = 1.0        # 1 = el odio se conserva; 1.5 = matar lo hace crecer
CERCANIA = 0.6          # peso por cada puerta de distancia: menor = se queda más cerca
TOPE = dict(chica=4, mediana=10, grande=14)      # criaturas vivas por sala
CON_ENEMIGOS = ("combate", "llave", "salida")


class Odio:
    def __init__(self, piso, numero, seed):
        self.piso, self.numero = piso, numero
        self.rng = random.Random(f"{seed}-odio-{numero}")
        self.total = self.rng.randint(*ODIO_PISO[numero])
        salas = [s.id for s in piso.salas if s.tipo in CON_ENEMIGOS]
        self.base = math.ceil(self.total / max(1, len(salas)))      # redondeo hacia arriba
        self.salas = {i: self.base for i in salas}

    def rango(self, sala):
        """Color: sube con el piso y cuando la sala acumula el doble de lo inicial."""
        furiosa = self.salas.get(sala, 0) >= 2 * self.base
        return min(2, (self.numero - 1) // 2 + furiosa)

    def comprar(self, sala, vivos, tope):
        """Tipos nuevos que caben en el odio de la sala, contando los que ya viven."""
        libre = self.salas.get(sala, 0) - sum(COSTE[t] for t in vivos)
        nuevos, usados = [], set(vivos)
        while len(vivos) + len(nuevos) < tope:
            opciones = {t: p for t, p in FAUNA[self.numero].items()
                        if COSTE[t] <= libre and not (t in UNICOS and t in usados)}
            if not opciones:
                break
            tipo = self.rng.choices(list(opciones), list(opciones.values()))[0]
            nuevos.append(tipo)
            usados.add(tipo)
            libre -= COSTE[tipo]
        return nuevos

    def morir(self, sala, tipo):
        """El odio de la criatura abandona su sala y se reparte, sobre todo cerca."""
        if sala not in self.salas or tipo not in COSTE:
            return
        self.salas[sala] -= COSTE[tipo]
        dist = self.piso.distancias(sala)
        otras = [i for i in self.salas if i != sala] or [sala]
        pesos = [CERCANIA ** dist[i] for i in otras]
        for i in self.rng.choices(otras, pesos, k=math.ceil(COSTE[tipo] * POR_MUERTE)):
            self.salas[i] += 1
