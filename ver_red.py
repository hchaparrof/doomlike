"""Visor de redes:  python ver_red.py
Clic en una sala: matar allí (odio). Flechas: semilla y nº de salas. C: limpiar odio."""
import random

import numpy as np
import pygame

from algoritmos import ALGORITMOS
from red import crear_piso, pagerank

W, H, PANEL = 1100, 720, 300
COLOR = dict(inicio=(220, 220, 220), combate=(150, 80, 75), tesoro=(230, 190, 40), llave=(80, 200, 230),
             santuario=(160, 90, 200), salida=(70, 180, 80), jefe=(255, 40, 40))


def ruta(piso, a, b, sin=None):
    """Camino más corto de a a b, sin usar la conexión 'sin'."""
    previo, cola = {a: None}, [a]
    for i in cola:
        for j in piso.salas[i].puertas.values():
            if j not in previo and {i, j} != sin:
                previo[j] = i
                cola.append(j)
    if b not in previo:
        return None
    camino = [b]
    while camino[-1] != a:
        camino.append(previo[camino[-1]])
    return camino[::-1]


def medir(piso):
    conexiones = sum(len(s.puertas) for s in piso.salas) // 2
    camino = ruta(piso, 0, piso.salida)
    obligadas = sum(ruta(piso, 0, piso.salida, {a, b}) is None for a, b in zip(camino, camino[1:]))
    return {"Conexiones": conexiones, "Ciclos": conexiones - len(piso.salas) + 1,
            "Callejones": sum(len(s.puertas) == 1 for s in piso.salas),
            "Pasos a la salida": len(camino) - 1, "Puertas sin alternativa": obligadas}


class Visor:
    def __init__(self):
        self.alg, self.n, self.bucles, self.seed = "anillo", 13, 0.0, 1
        self.calor, self.botones, self.media = {}, [], None
        self.fuente, self.titulo = pygame.font.Font(None, 24), pygame.font.Font(None, 34)
        self.generar()

    def generar(self):
        self.piso = crear_piso(1, self.n, self.seed, False, self.alg, self.bucles)
        self.calor, self.media = {}, None

    def cambiar(self, **k):
        for nombre, valor in k.items():
            setattr(self, nombre, valor)
        self.n, self.bucles = min(max(self.n, 5), 60), min(max(self.bucles, 0.0), 1.0)
        self.generar()

    def promediar(self):
        datos = [medir(crear_piso(1, self.n, s, False, self.alg, self.bucles)) for s in range(200)]
        self.media = {k: np.mean([d[k] for d in datos]) for k in datos[0]}

    def posiciones(self):
        c = np.array([s.celda for s in self.piso.salas], float)
        ancho = c.max(0) - c.min(0)
        paso = min(110, (W - PANEL - 80) / max(ancho[0], 1), (H - 80) / max(ancho[1], 1))
        centro = np.array([PANEL + (W - PANEL) / 2, H / 2])
        return (c - (c.max(0) + c.min(0)) / 2) * paso + centro, paso

    def boton(self, s, texto, rect, accion, activo=False):
        r = pygame.Rect(rect)
        pygame.draw.rect(s, (90, 110, 150) if activo else (55, 58, 68), r, border_radius=5)
        img = self.fuente.render(texto, True, (240, 240, 240))
        s.blit(img, img.get_rect(center=r.center))
        self.botones.append((r, accion))

    def texto(self, s, t, pos, color=(220, 220, 220), fuente=None):
        s.blit((fuente or self.fuente).render(t, True, color), pos)

    def dibujar(self, s):
        s.fill((22, 24, 30))
        self.botones = []
        pos, paso = self.posiciones()
        camino = ruta(self.piso, 0, self.piso.salida)
        en_camino = [{a, b} for a, b in zip(camino, camino[1:])]
        for sala in self.piso.salas:
            for j in sala.puertas.values():
                marcada = {sala.id, j} in en_camino
                pygame.draw.line(s, (240, 220, 120) if marcada else (110, 115, 130),
                                 pos[sala.id], pos[j], 6 if marcada else 3)
        odio = pagerank(self.piso, self.calor) - pagerank(self.piso)
        lado = max(12, paso * 0.5)
        for sala in self.piso.salas:
            r = pygame.Rect(0, 0, lado, lado)
            r.center = pos[sala.id]
            pygame.draw.rect(s, COLOR[sala.tipo], r, border_radius=6)
            sube = max(odio[sala.id], 0) / max(odio.max(), 1e-9) if self.calor else 0
            if sube > 0.02:
                pygame.draw.rect(s, (255, int(200 * (1 - sube)), 0), r.inflate(10, 10), int(2 + 6 * sube), 8)
            if sala.tipo != "combate":
                letra = "X" if sala.tipo == "salida" else sala.tipo[0].upper()
                img = self.fuente.render(letra, True, (20, 20, 20))
                s.blit(img, img.get_rect(center=r.center))
        self.panel(s)

    def panel(self, s):
        pygame.draw.rect(s, (32, 35, 43), (0, 0, PANEL, H))
        self.texto(s, "Algoritmo", (16, 14), fuente=self.titulo)
        for i, a in enumerate(ALGORITMOS):
            self.boton(s, a, (16 + i % 2 * 136, 46 + i // 2 * 34, 130, 28),
                       lambda a=a: self.cambiar(alg=a), a == self.alg)
        y = 226
        for etiqueta, valor, menos, mas in (
                ("Salas", self.n, lambda: self.cambiar(n=self.n - 1), lambda: self.cambiar(n=self.n + 1)),
                ("Bucles extra", f"{self.bucles:.0%}", lambda: self.cambiar(bucles=round(self.bucles - 0.05, 2)),
                 lambda: self.cambiar(bucles=round(self.bucles + 0.05, 2))),
                ("Semilla", self.seed, lambda: self.cambiar(seed=self.seed - 1), lambda: self.cambiar(seed=self.seed + 1))):
            self.texto(s, f"{etiqueta}: {valor}", (16, y + 6))
            self.boton(s, "-", (200, y, 36, 28), menos)
            self.boton(s, "+", (244, y, 36, 28), mas)
            y += 36
        self.boton(s, "Semilla al azar", (16, y, 264, 28), lambda: self.cambiar(seed=random.randrange(10**6)))
        self.boton(s, "Promediar 200 semillas", (16, y + 34, 264, 28), self.promediar)
        y += 80
        self.texto(s, "Esta red" + ("   /   media" if self.media else ""), (16, y), fuente=self.titulo)
        for k, v in medir(self.piso).items():
            y += 26
            self.texto(s, f"{k}: {v}" + (f"   /   {self.media[k]:.1f}" if self.media else ""), (16, y + 6))
        self.texto(s, "Clic en una sala: odio.  C: limpiar", (16, H - 28), (150, 155, 170))

    def evento(self, e):
        if e.type == pygame.KEYDOWN:
            saltos = {pygame.K_LEFT: ("seed", -1), pygame.K_RIGHT: ("seed", 1),
                      pygame.K_DOWN: ("n", -1), pygame.K_UP: ("n", 1)}
            if e.key in saltos:
                k, d = saltos[e.key]
                self.cambiar(**{k: getattr(self, k) + d})
            elif e.key == pygame.K_c:
                self.calor = {}
        elif e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
            for r, accion in self.botones:
                if r.collidepoint(e.pos):
                    return accion()
            pos, paso = self.posiciones()
            d = np.linalg.norm(pos - e.pos, axis=1)
            if d.min() < paso * 0.35:
                i = int(d.argmin())
                self.calor[i] = self.calor.get(i, 0) + 2


def main():
    pygame.init()
    s = pygame.display.set_mode((W, H))
    pygame.display.set_caption("Visor de redes")
    visor, reloj = Visor(), pygame.time.Clock()
    while True:
        for e in pygame.event.get():
            if e.type == pygame.QUIT:
                return
            visor.evento(e)
        visor.dibujar(s)
        pygame.display.flip()
        reloj.tick(30)


if __name__ == "__main__":
    main()
