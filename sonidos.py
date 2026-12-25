"""Catálogo de sonidos: sounds/<nombre>.wav (o .ogg) o generados por código.

Para variantes: sounds/<nombre>_1.wav, <nombre>_2.wav...
"""
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pygame

SR = 44100
CARPETA = Path(__file__).parent / "sounds"


@dataclass(frozen=True)
class Sonido:
    bus: str
    volumen: float = 1.0
    prioridad: int = 5          # mayor = más difícil de robar
    maximo: int = 0             # instancias a la vez (0 = sin límite)
    espera: float = 0.0         # segundos mínimos entre repeticiones
    alcance: float = 12.0       # metros (solo sonidos con posición)


CATALOGO = {
    "puerta":        Sonido("juego", 0.9, 7, maximo=3, alcance=14),
    "teleport":      Sonido("juego", 0.7, 8, maximo=1, espera=0.5),
    "paso_piedra":   Sonido("juego", 0.35, 2, maximo=3),
    "paso_madera":   Sonido("juego", 0.40, 2, maximo=3),
    "paso_baldosa":  Sonido("juego", 0.30, 2, maximo=3),
    "paso_pasto":    Sonido("juego", 0.30, 2, maximo=3),
    "portal":        Sonido("ambiente", 0.6, 6, alcance=9),
    "cueva":         Sonido("ambiente", 0.35, 9),
    "viento":        Sonido("ambiente", 0.35, 9),
    "clic":          Sonido("interfaz", 0.5, 5, espera=0.03),
}


def _tiempo(dur):
    return np.arange(int(SR * dur)) / SR


def _ruido(rng, n, bajo, alto):
    """Ruido filtrado por FFT. Al ser circular, se repite sin chasquidos."""
    espectro = np.fft.rfft(rng.standard_normal(n))
    f = np.fft.rfftfreq(n, 1 / SR)
    espectro[(f < bajo) | (f > alto)] = 0
    x = np.fft.irfft(espectro, n)
    return x / np.abs(x).max()


def _sintetizar(nombre, rng):
    tono = rng.uniform(0.9, 1.1)
    if nombre.startswith("paso_"):
        bajo, alto, caida = dict(piedra=(80, 1800, 45), madera=(60, 700, 30),
                                 baldosa=(300, 4500, 70),
                                 pasto=(1200, 6000, 25))[nombre[5:]]
        t = _tiempo(0.16)
        x = _ruido(rng, len(t), bajo * tono, alto * tono) * np.exp(-t * caida)
    elif nombre == "puerta":
        t = _tiempo(0.95)
        roce = _ruido(rng, len(t), 60, 900) * (0.6 + 0.4 * np.sin(2 * np.pi * 11 * t))
        x = roce * np.minimum(t * 12, 1) * np.minimum((0.95 - t) * 6, 1)
    elif nombre == "teleport":
        t = _tiempo(0.8)
        x = np.sin(2 * np.pi * (200 * t + 500 * t * t)) * np.sin(np.pi * t / 0.8)
    elif nombre == "clic":
        t = _tiempo(0.05)
        x = np.sin(2 * np.pi * 1400 * tono * t) * np.exp(-t * 90)
    elif nombre == "portal":            # frecuencias enteras: el bucle cierra justo
        t = _tiempo(2.0)
        x = (np.sin(2 * np.pi * 110 * t) + 0.6 * np.sin(2 * np.pi * 165 * t)
             + 0.3 * np.sin(2 * np.pi * 441 * t)) * (0.75 + 0.25 * np.sin(2 * np.pi * 2 * t)) / 1.9
    elif nombre == "cueva":
        t = _tiempo(8.0)
        x = _ruido(rng, len(t), 30, 180) * (0.7 + 0.3 * np.sin(2 * np.pi * t / 8))
    elif nombre == "viento":
        t = _tiempo(8.0)
        x = _ruido(rng, len(t), 200, 900) * (0.55 + 0.45 * np.sin(2 * np.pi * 2 * t / 8))
    else:
        raise KeyError(f"Sin archivo ni sintetizador para '{nombre}'")
    onda = (np.clip(x, -1, 1) * 0.8 * 32767).astype(np.int16)
    return pygame.sndarray.make_sound(np.column_stack([onda, onda]))


def cargar():
    """Requiere el mixer ya iniciado. Devuelve {nombre: [variantes]}."""
    rng = np.random.default_rng(1)
    sonidos = {}
    for nombre in CATALOGO:
        archivos = [p for ext in ("wav", "ogg")
                    for patron in (f"{nombre}.{ext}", f"{nombre}_[0-9].{ext}")
                    for p in sorted(CARPETA.glob(patron))]
        if archivos:
            sonidos[nombre] = [pygame.mixer.Sound(str(p)) for p in archivos]
        else:
            variantes = 4 if nombre.startswith("paso_") else 1
            sonidos[nombre] = [_sintetizar(nombre, rng) for _ in range(variantes)]
    return sonidos
