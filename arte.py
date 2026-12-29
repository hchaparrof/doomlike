"""Dibuja cada cuadro a partir de piezas sueltas: patas, pinzas, antenas y percebes."""
import math
import random
import re

import pygame

from bestiario import COLORES, CUADROS, TIPOS

NEGRO = (16, 16, 16)


def tono(c, f):
    return tuple(max(0, min(255, int(v * f))) for v in c)


def elipse(s, c, x, y, rx, ry):
    pygame.draw.ellipse(s, c, (x - rx, y - ry, 2 * rx, 2 * ry))
    pygame.draw.ellipse(s, tono(c, .55), (x - rx, y - ry, 2 * rx, 2 * ry), 1)


def pata(s, c, x, y, lado, fase):
    """Dos palitos: la rodilla sube y el pie avanza según la fase."""
    sube = max(0, math.sin(fase)) * 4
    rodilla = (x + lado * 7, y + 2 - sube)
    pie = (x + lado * (10 + math.cos(fase) * 2), min(62, y + 13 - sube))
    pygame.draw.lines(s, tono(c, .7), False, [(x, y), rodilla, pie], 2)


def pinza(s, c, base, x, y, r, abre, mira):
    """Brazo, palma y dos dedos; 'abre' en radianes, 'mira' = hacia dónde apunta."""
    claro, borde = tono(c, 1.15), tono(c, .45)
    pygame.draw.line(s, borde, base, (x, y), max(3, r // 2) + 2)
    pygame.draw.line(s, c, base, (x, y), max(3, r // 2))
    en = lambda a, d: (x + math.cos(a) * d, y + math.sin(a) * d)
    for signo in (-1, 1):                                  # dedos independientes
        a = mira + signo * (abre + .28)
        dedo = [en(a - 1.3, r * .5), en(a, r * 1.55), en(a + 1.3, r * .5)]
        pygame.draw.polygon(s, claro, dedo)
        pygame.draw.polygon(s, borde, dedo, 1)
    elipse(s, claro, x, y, r * .65, r * .65)


def antena(x, y, lado, largo, fase):
    """Puntos de una antena: el ángulo se va doblando desde la base."""
    a, pts = -math.pi / 2 + lado * .5, [(x, y)]
    for i in range(1, 7):
        a += lado * .16 + math.sin(fase + i * .7) * .07
        x, y = x + math.cos(a) * largo / 6, y + math.sin(a) * largo / 6
        pts.append((x, y))
    return pts


def percebes(s, n, x, y, rx, ry, semilla):
    rng = random.Random(semilla)
    for _ in range(n):
        a, d = rng.uniform(0, math.tau), rng.uniform(.3, .9)
        p = (x + math.cos(a) * rx * d, y + math.sin(a) * ry * d)
        r = rng.choice([2, 2, 3])
        pygame.draw.circle(s, (205, 196, 170), p, r)
        pygame.draw.circle(s, (70, 60, 50), p, max(1, r - 2))


def pintar(tipo, rango, vista, estado, i):
    t, color = TIPOS[tipo], COLORES[rango]
    c = t.cuerpo
    s = pygame.Surface((64, 64), pygame.SRCALPHA)
    if estado == "oculto":                               # parece una roca
        elipse(s, (122, 116, 104), 32, 46, 22, 17)
        elipse(s, (122, 116, 104), 25, 36, 11, 9)
        percebes(s, c["percebes"], 32, 44, 20, 14, tipo)
        pygame.draw.circle(s, color, (30, 50), 1)
        return s
    fase = math.tau * i / CUADROS[estado][0]
    camina, ataca = estado == "camina", estado == "ataca"
    bote = math.sin(fase * 2) * 1.5 if camina else math.sin(fase) if estado == "quieto" else 0
    alza = [6, 12, -2][i] if ataca else 0                # sube, abre y golpea
    abre = [.35, .9, .05][i] if ataca else .25 + .1 * math.sin(fase)
    ancho, largo = c["ancho"], c["largo"]
    y = 40 - bote
    pasos = fase if camina else 0
    if vista == "l":                                     # perfil mirando a la derecha
        rx, ry = largo * 1.15, ancho * .6
        for k in range(c["patas"]):
            for lado in (-1, 1):
                pata(s, color, 24 + k * 6, y + 3, lado, pasos + k * 1.7 + (lado > 0) * math.pi)
        elipse(s, tono(color, .8), 32 - rx + 2, y + 2, 7, 5)                      # cola
        elipse(s, color, 32, y, rx, ry)
        elipse(s, color, 32 + rx - 3, y - 3, 8, 7)
        if c["antenas"]:
            for k in (0, 1):
                pygame.draw.lines(s, color, False, antena(32 + rx, y - 8, 1 - 2 * k, c["antenas"], fase + k), 1)
        r = max(c["pinzas"])
        if r:
            pinza(s, color, (40, y + 2), min(53, 32 + rx), y + 6 - alza, max(3, r - 2), abre, -.15)
        percebes(s, c["percebes"], 30, y - 2, rx * .7, ry * .7, tipo + "l")
        pygame.draw.circle(s, NEGRO, (32 + rx, y - 6), 2)
    else:
        frente = vista == "f"
        for k in range(c["patas"]):
            for lado in (-1, 1):
                pata(s, color, 32 + lado * ancho * .7, y + k * 4 - 2, lado, pasos + k * 2 + (lado > 0) * math.pi)
        cabeza = y - largo + 4
        if not frente:
            for g in (-7, 0, 7):                          # abanico de la cola
                elipse(s, tono(color, .75), 32 + g, y + largo - 2, 5, 7)
        elipse(s, color, 32, y, ancho, largo)
        elipse(s, color, 32, cabeza, ancho * .7, 7)
        if c["antenas"]:
            for lado in (-1, 1):
                pygame.draw.lines(s, color, False, antena(32 + lado * 4, cabeza - 4, lado, c["antenas"], fase + lado), 2)
        for k, r in enumerate(c["pinzas"]):              # izquierda y derecha en pantalla
            if r:
                lado = (-1 if k == 0 else 1) * (1 if frente else -1)
                x = 32 + lado * (31 - r * .7)
                pinza(s, color, (32 + lado * ancho * .6, y + 2), x, y - 11 - alza, r, abre, -math.pi / 2 - lado * .2)
        percebes(s, c["percebes"] + (0 if frente else 3), 32, y + 2, ancho * .8, largo * .7, tipo + vista)
        if frente:
            for lado in (-1, 1):
                pygame.draw.circle(s, (255, 32, 16) if ataca else NEGRO, (32 + lado * 4, cabeza - 1), 2)
    if estado == "dolor":
        s.fill((120, 120, 120, 0), special_flags=pygame.BLEND_RGBA_ADD)
    if estado == "muerto":                               # se desploma
        alto = [34, 16][i]
        final = pygame.Surface((64, 64), pygame.SRCALPHA)
        final.blit(pygame.transform.scale(s, (64, alto)), (0, 64 - alto))
        return final
    return s


def luz(tipo, rango, i):
    """Capa aparte que brilla sin sombra: las puntas de las antenas."""
    t = TIPOS[tipo]
    s = pygame.Surface((64, 64), pygame.SRCALPHA)
    cabeza = 40 - t.cuerpo["largo"] + 4
    for lado in (-1, 1):
        for p in antena(32 + lado * 4, cabeza - 4, lado, t.cuerpo["antenas"], math.tau * i / 4 + lado)[3:]:
            pygame.draw.circle(s, (140, 255, 230, 120 + 40 * i), p, 1)
    return s


def cuadro(nombre):
    """Superficie de 'tipo0_f_camina2', o None si el nombre no es de un enemigo."""
    m = re.fullmatch(r"([a-z]+)([0-2])_(?:([fle])_([a-z]+)(\d)|luz_(\d))", nombre)
    if not m or m[1] not in TIPOS:
        return None
    if m[6]:
        return luz(m[1], int(m[2]), int(m[6]))
    return pintar(m[1], int(m[2]), m[3], m[4], int(m[5]))
