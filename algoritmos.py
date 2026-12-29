"""Algoritmos de red sobre rejilla. Interfaz común:
    f(n, rng) -> Trazado con n celdas, todas conectadas; celdas[0] es el inicio."""
PASOS = ((0, -1), (0, 1), (-1, 0), (1, 0))


class Trazado:
    def __init__(self):
        self.celdas, self.aristas = {(0, 0): None}, {}      # dicts: orden estable

    def unir(self, a, b):
        self.celdas[a] = self.celdas[b] = None
        self.aristas[frozenset((a, b))] = None


def vecinas(c):
    return [(c[0] + x, c[1] + y) for x, y in PASOS]


def libres(t, c):
    return [v for v in vecinas(c) if v not in t.celdas]


def crecer(t, n, rng, elegir):
    """Árbol creciente: 'elegir' decide desde qué celda crece (define el carácter)."""
    activas = list(t.celdas)
    while len(t.celdas) < n:
        c = elegir(activas)
        opciones = libres(t, c)
        if not opciones:
            activas.remove(c)
            continue
        nueva = rng.choice(opciones)
        t.unir(c, nueva)
        activas.append(nueva)
    return t


def ramas(n, rng):
    t = Trazado()
    while len(t.celdas) < n:
        c = rng.choice(list(t.celdas))
        nueva = rng.choice(vecinas(c))
        juntas = sum(v in t.celdas for v in vecinas(nueva))
        if nueva not in t.celdas and (juntas == 1 or rng.random() > 0.8):
            t.unir(c, nueva)
    return t


def profundidad(n, rng):
    return crecer(Trazado(), n, rng, lambda a: a[-1])


def prim(n, rng):
    return crecer(Trazado(), n, rng, rng.choice)


def mezcla(n, rng):
    return crecer(Trazado(), n, rng, lambda a: a[-1] if rng.random() < 0.7 else rng.choice(a))


def _mancha(n, rng):
    return list(prim(n, rng).celdas)


def kruskal(n, rng):
    celdas, t = _mancha(n, rng), Trazado()
    padre = {c: c for c in celdas}

    def raiz(c):
        while padre[c] != c:
            padre[c] = c = padre[padre[c]]
        return c

    pares = [(c, v) for c in celdas for v in vecinas(c) if v in padre and c < v]
    rng.shuffle(pares)
    for a, b in pares:
        if raiz(a) != raiz(b):
            padre[raiz(a)] = raiz(b)
            t.unir(a, b)
    return t


def wilson(n, rng):
    celdas, t = _mancha(n, rng), Trazado()
    validas, dentro = set(celdas), {celdas[0]}
    for inicio in celdas:
        c, sigue = inicio, {}
        while c not in dentro:                          # camino aleatorio
            sigue[c] = rng.choice([v for v in vecinas(c) if v in validas])
            c = sigue[c]
        c = inicio
        while c not in dentro:                          # sin sus bucles
            dentro.add(c)
            t.unir(c, sigue[c])
            c = sigue[c]
    return t


def caminata(n, rng):
    t, c = Trazado(), (0, 0)
    while len(t.celdas) < n:
        v = rng.choice(vecinas(c))
        if v not in t.celdas or rng.random() < 0.15:
            t.unir(c, v)
        c = v
    return t


def _anillo(t, x0, y0, ancho, alto):
    borde = ([(x, y0) for x in range(x0, x0 + ancho)]
             + [(x0 + ancho - 1, y) for y in range(y0 + 1, y0 + alto)]
             + [(x, y0 + alto - 1) for x in range(x0 + ancho - 2, x0 - 1, -1)]
             + [(x0, y) for y in range(y0 + alto - 2, y0, -1)])
    for a, b in zip(borde, borde[1:] + borde[:1]):
        t.unir(a, b)


def _ramificar(t, n, rng, largo=2):
    """Callejones cortos que salen de lo ya construido (donde van los premios)."""
    while len(t.celdas) < n:
        c = rng.choice(list(t.celdas))
        for _ in range(rng.randint(1, largo)):
            opciones = libres(t, c)
            if not opciones or len(t.celdas) >= n:
                break
            nueva = rng.choice(opciones)
            t.unir(c, nueva)
            c = nueva
    return t


def _lados(celdas_anillo, rng):
    medio = max(4, celdas_anillo // 2 + 2)              # ancho + alto
    ancho = rng.randint(max(2, medio // 2 - 1), max(2, medio - max(2, medio // 2 - 1)))
    return ancho, max(2, medio - ancho)


def anillo(n, rng):
    t = Trazado()
    ancho, alto = _lados(int(n * 0.65), rng)
    while 2 * (ancho + alto) - 4 > n:
        ancho, alto = max(2, ancho - 1), alto if ancho > 2 else alto - 1
    _anillo(t, 0, 0, ancho, alto)
    return _ramificar(t, n, rng)


def ocho(n, rng):
    """Dos anillos que comparten un lado."""
    lado = 3 if n >= 16 else 2
    if n < 6:
        return anillo(n, rng)
    t = Trazado()
    _anillo(t, 0, 0, lado, lado)
    _anillo(t, lado - 1, 0, lado, lado)
    return _ramificar(t, n, rng)


ALGORITMOS = dict(ramas=ramas, anillo=anillo, ocho=ocho, profundidad=profundidad, mezcla=mezcla,
                  prim=prim, kruskal=kruskal, wilson=wilson, caminata=caminata)
