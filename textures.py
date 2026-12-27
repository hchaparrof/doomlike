"""Texturas: textures/<name>.png o generadas por código."""
from pathlib import Path

import numpy as np
import pygame

TEX = 64
NAMES = ["piedra", "madera", "baldosa", "pasto", "portal", "cielo", "abismo"]


def texture(name):
    """Usa textures/<name>.png si existe; si no, genera una."""
    file = Path(__file__).parent / "textures" / f"{name}.png"
    if file.exists():
        img = pygame.transform.scale(pygame.image.load(str(file)), (TEX, TEX))
        return pygame.surfarray.array3d(img)
    x, y = np.indices((TEX, TEX))
    noise = np.random.default_rng(1).integers(-14, 15, (TEX, TEX))
    if name == "madera":
        base, line = (130, 88, 48), (y % 16 < 2) | ((x + y // 16 * 23) % 64 < 2)
    elif name == "baldosa":
        base, line = (170, 80, 60), (x % 32 < 2) | (y % 32 < 2)
    elif name == "pasto":
        base, line = (60, 120, 50), noise > 9
    elif name == "portal":
        base, line = (40, 190, 220), (np.hypot(x - 32, y - 32) % 12 < 4)
    else:
        base, line = (120, 120, 125), (y % 32 < 2) | ((x + y // 32 * 32) % 64 < 2)
    img = np.array(base) + noise[..., None]
    img[line] = img[line] * 0.6
    return np.clip(img, 0, 255).astype(np.uint8)
