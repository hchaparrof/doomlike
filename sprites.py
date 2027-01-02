"""Sprites: textures/sprites/<name>.svg o .png, con transparencia."""
from pathlib import Path

import numpy as np
import pygame

SIZE = 64
LEJOS = 28.0        # metros: más allá no se manda a la GPU
NAMES = ["barril", "lampara", "planta"]


def image(name):
    """PNG propio si existe; si no, el SVG. A ambos se les agrega grano."""
    if ":" in name:                     # parte de un enemigo articulado
        from marioneta import imagen
        return imagen(name)
    folder = Path(__file__).parent / "textures" / "sprites"
    for file in (folder / f"{name}.png", folder / f"{name}.svg"):
        if file.exists():
            break
    else:
        if name.startswith("obj_"):     # objetos: generados en memoria
            from crear_objetos import imagen
            return imagen(name)
        surf = pygame.Surface((SIZE, SIZE), pygame.SRCALPHA)
        surf.fill((255, 0, 255, 255))       # no hay imagen: se nota
        return surf
    surf = pygame.transform.scale(pygame.image.load(str(file)), (SIZE, SIZE))
    if file.suffix == ".svg":
        rows = np.frombuffer(pygame.image.tobytes(surf, "RGBA"), np.uint8)
        pixels = rows.reshape(SIZE, SIZE, 4).astype(np.int16)
        pixels[..., :3] += np.random.default_rng(1).integers(-14, 15, (SIZE, SIZE, 1))
        data = np.clip(pixels, 0, 255).astype(np.uint8).tobytes()
        surf = pygame.image.frombytes(data, (SIZE, SIZE), "RGBA")
    return surf


def names_for(level):
    return NAMES + sorted({s["name"] for s in level.sprites} - set(NAMES))


def atlas(level):
    """[capa, filas, columnas, RGBA] para la textura de la GPU."""
    data = b"".join(pygame.image.tobytes(image(n), "RGBA") for n in names_for(level))
    return np.frombuffer(data, np.uint8).reshape(-1, SIZE, SIZE, 4)


def sprite_data(level, viewer=None):
    """8 floats por sprite, del más lejano al más cercano (para mezclar bien)."""
    names = names_for(level)
    sprites = level.sprites
    if viewer is not None:
        sprites = sorted((s for s in sprites if s["height"] > 0 and np.linalg.norm(s["pos"] - viewer) < LEJOS),
                         key=lambda s: -np.linalg.norm(s["pos"] - viewer))
    rows = [[*s["pos"], s["width"], s["height"], names.index(s["name"]) + 256 * s.get("material", 0) + 1024 * s.get("efecto", 0)
             + 262144 * round(63 * s.get("valor", 0)), s["glow"], s["z"], s.get("giro", 0.0)]
            for s in sprites]
    if viewer is not None:          # relleno: el shader corta en la primera capa negativa
        rows += [[0, 0, 0, 0, -1, 0, 0, 0]] * (max(len(level.sprites), 1) - len(rows))
    return np.array(rows or [[0] * 8], np.float32)     # el buffer no puede estar vacío
