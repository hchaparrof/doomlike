"""python ver_marioneta.py [tipo]   Izq/der: girar  Espacio: animación  R: rango  B: romper pinza
Recarga los JSON y SVG con F5. No simula la luz del shader."""
import math
import sys

import numpy as np
import pygame

from marioneta import crear, imagen

ESCALA, ANCHO, ALTO = 500, 700, 600


def cuadro(s, e, angulo, t):
    observador = np.array([-3.0, 0.0])
    e.rumbo = np.array([-math.cos(angulo), math.sin(angulo)])
    clip = e.clips[e._clip()]
    if e.anim == "ataca":
        e.reloj = e.aviso * (1 - t % 1.3)
    e.tiempo = t if clip.get("bucle") else t % 1.5
    e.pintar(observador)
    s.fill((22, 34, 44))
    for c in sorted(e.sprites.values(), key=lambda c: -np.linalg.norm(c["pos"] - observador)):
        if not c["height"]:
            continue
        img = pygame.transform.scale(imagen(c["name"]), (abs(c["width"]) * ESCALA, c["height"] * ESCALA))
        img = pygame.transform.rotate(pygame.transform.flip(img, c["width"] < 0, False), math.degrees(c["giro"]))
        centro = (ANCHO / 2 + c["pos"][1] * ESCALA, ALTO - 120 - (c["z"] + c["height"] / 2) * ESCALA)
        s.blit(img, img.get_rect(center=centro))


def main():
    tipo = sys.argv[1] if len(sys.argv) > 1 else "cangrejo"
    pygame.init()
    s, reloj = pygame.display.set_mode((ANCHO, ALTO)), pygame.time.Clock()
    e, rango, angulo, k, t = crear(tipo, (0, 0)), 0, 0.0, 0, 0.0
    e.crear_sprites()
    while True:
        dt = reloj.tick(30) / 1000
        t += dt
        for ev in pygame.event.get():
            if ev.type == pygame.QUIT:
                return
            if ev.type != pygame.KEYDOWN:
                continue
            if ev.key == pygame.K_SPACE:
                k, t = k + 1, 0.0
            elif ev.key == pygame.K_b:
                e.rotas ^= {"pinza_grande"}
            elif ev.key in (pygame.K_r, pygame.K_F5):
                rango = (rango + (ev.key == pygame.K_r)) % 3
                e = crear(tipo, (0, 0), rango)
                e.crear_sprites()
        teclas = pygame.key.get_pressed()
        angulo += (teclas[pygame.K_RIGHT] - teclas[pygame.K_LEFT]) * 2 * dt
        nombre = list(e.clips)[k % len(e.clips)]
        e.ataque = nombre
        e.anim = "ataca" if "dur" not in e.clips[nombre] else nombre
        cuadro(s, e, angulo, t)
        pygame.display.set_caption(f"{tipo} - {nombre} - rango {rango + 1}")
        pygame.display.flip()


if __name__ == "__main__":
    main()
