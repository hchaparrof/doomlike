"""Voz de cada enemigo, sintetizada a partir de Tipo.voz. sounds/<nombre>.wav la reemplaza."""
import numpy as np
import pygame

import sonidos
from bestiario import TIPOS

# evento: (duración, multiplicador de tono, volumen, alcance)
EVENTOS = dict(paso=(.10, 1.6, .18, 9), alerta=(.40, 1.0, .5, 16), ataca=(.30, 1.3, .6, 14),
               dolor=(.14, 1.8, .5, 14), muerte=(.60, .6, .6, 16))


def onda(tipo, evento, sr):
    hz, ruido, clics = TIPOS[tipo].voz
    dur, mult, _, _ = EVENTOS[evento]
    t = np.arange(int(sr * dur)) / sr
    n = 1 if evento == "dolor" else 2 if evento == "paso" else clics
    golpes = np.exp(-((t * n / dur) % 1) * 5)                     # chasquidos
    barrido = 1 - .5 * t / dur if evento == "muerte" else 1
    x = np.sin(2 * np.pi * hz * mult * barrido * t)
    x = (1 - ruido) * x + ruido * np.random.default_rng(int(hz)).uniform(-1, 1, len(t))
    return (x * golpes * np.minimum(1, (dur - t) * 20) * 18000).astype(np.int16)


def registrar(audio):
    if not audio.activo:
        return
    for tipo in TIPOS:
        for evento, (_, _, volumen, alcance) in EVENTOS.items():
            nombre = f"{tipo}_{evento}"
            sonidos.CATALOGO[nombre] = sonidos.Sonido("juego", volumen, 3 if evento == "paso" else 6,
                                                      maximo=3, alcance=alcance)
            archivo = sonidos.CARPETA / f"{nombre}.wav"
            y = onda(tipo, evento, sonidos.SR)
            audio.sonidos[nombre] = [pygame.mixer.Sound(str(archivo)) if archivo.exists()
                                     else pygame.sndarray.make_sound(np.column_stack([y, y]))]
