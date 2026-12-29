"""Bloques de botín, mochila y krill. Lógica pura."""
import random

POR_BLOQUE, VISIBLES, MAX_BLOQUES = 4, 2, 3
LASTRE = 0.08               # velocidad que quita cada bloque

# nombre: (categoría, valor)
OBJETOS = {
    "concha": ("resto", 4), "perla rota": ("resto", 10), "huevos": ("huevo", 25),
    "pinza": ("pieza", 1), "antena": ("pieza", 1),
    "vendas": ("cura", 30), "balas": ("municion", 16),
    "coral rojo": ("ofrenda", 1), "parasito": ("malo", -12), "piedra": ("nada", 0),
}
# La pista es lo que el jugador aprende a leer: qué suele haber dentro (pesos)
PISTAS = {
    "late":      {"huevos": 5, "parasito": 3, "antena": 1, "piedra": 1},
    "tintinea":  {"concha": 5, "perla rota": 3, "balas": 2, "piedra": 1},
    "gotea":     {"pinza": 3, "antena": 3, "parasito": 2, "concha": 2},
    "cruje":     {"vendas": 3, "balas": 4, "concha": 2, "piedra": 2},
    "esta frio": {"coral rojo": 3, "perla rota": 2, "piedra": 3},
}
# Más hondo: menos bloques y más valiosos.  piso: (prob. en sala de combate, multiplicador)
PROFUNDIDAD = {1: (.6, 1.0), 2: (.5, 1.3), 3: (.45, 1.7), 4: (.4, 2.2), 5: (.35, 3.0)}


class Bloque:
    def __init__(self, pista, rng, multiplicador=1.0):
        self.pista, self.mult = pista, multiplicador
        nombres, pesos = zip(*PISTAS[pista].items())
        self.objetos = rng.choices(nombres, pesos, k=POR_BLOQUE)   # decidido al crearse

    @property
    def visibles(self):
        return self.objetos[:VISIBLES]


class Mochila:
    def __init__(self):
        self.bloques, self.krill, self.ofrendas, self.piezas = [], 0, 0, []

    def recoger(self, bloque):
        if len(self.bloques) >= MAX_BLOQUES:
            return False
        self.bloques.append(bloque)
        return True

    def soltar(self, i):
        return self.bloques.pop(i) if 0 <= i < len(self.bloques) else None

    def velocidad(self):
        return 1.0 - LASTRE * len(self.bloques)

    def olor(self):
        """Metros de recorrido a los que te huelen. El krill y los huevos huelen."""
        huevos = sum(b.objetos.count("huevos") for b in self.bloques)
        return min(12.0, self.krill / 8 + 1.5 * huevos)

    def gastar(self, cantidad):
        if self.krill < cantidad:
            return False
        self.krill -= cantidad
        return True

    def entregar(self):
        """En el santuario: abre todo. Devuelve (cura, balas, texto)."""
        cura = balas = ganado = 0
        vistos = []
        for b in self.bloques:
            for nombre in b.objetos:
                categoria, valor = OBJETOS[nombre]
                vistos.append(nombre)
                if categoria in ("resto", "huevo", "malo"):
                    ganado += round(valor * b.mult)
                elif categoria == "cura":
                    cura += valor
                elif categoria == "municion":
                    balas += valor
                elif categoria == "pieza":
                    self.piezas.append(nombre)
                elif categoria == "ofrenda":
                    self.ofrendas += 1
        self.bloques = []
        self.krill = max(0, self.krill + ganado)
        resumen = ", ".join(f"{n} x{vistos.count(n)}" for n in dict.fromkeys(vistos))
        return cura, balas, f"{resumen} | krill {ganado:+d}"


def crear_botin(piso, numero, seed):
    """{sala: [bloques]} y {sala: krill suelto} para un piso."""
    rng = random.Random(f"{seed}-botin-{numero}")
    prob, mult = PROFUNDIDAD[numero]
    bloques, krill = {}, {}
    for s in piso.salas:
        cuantos = 2 if s.tipo == "tesoro" else int(s.tipo in ("combate", "llave", "salida") and rng.random() < prob)
        bloques[s.id] = [Bloque(rng.choice(list(PISTAS)), rng, mult) for _ in range(cuantos)]
        if s.tipo == "combate" and rng.random() < .4:
            krill[s.id] = rng.randint(4, 12)
    return bloques, krill
