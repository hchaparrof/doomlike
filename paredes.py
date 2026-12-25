"""Engrosa cada segmento en un prisma de 4 caras, con las uniones en inglete."""
import numpy as np

from world import HALF


def perp(v):
    return np.stack([-v[:, 1], v[:, 0]], axis=1)


def wall_data(level):
    """(4N, 8) float32: cara (x1, y1, x2, y2) y color (r, g, b, sombra)."""
    # Vectorizado: se ejecuta en cada fotograma
    a, b = level.a, level.b
    edge = b - a
    d = edge / np.linalg.norm(edge, axis=1, keepdims=True)
    count = len(a)
    door = np.zeros(count, bool)
    door[level.doors] = True
    h = np.where(door, HALF * 0.6, HALF)[:, None]
    n = perp(d)

    # Extremos (primero los a, luego los b) y dirección que sale de cada punto
    _, nodo = np.unique(np.round(np.vstack([a, b]), 3), axis=0, return_inverse=True)
    nodo = nodo.ravel()
    sale = np.vstack([d, -d])
    firme = ~np.tile(door, 2)           # las puertas se mueven: no se unen
    cuantos = np.bincount(nodo[firme], minlength=nodo.max() + 1)
    suma = np.zeros((len(cuantos), 2))
    np.add.at(suma, nodo[firme], sale[firme])
    unido = firme & (cuantos[nodo] == 2)
    vecino = suma[nodo] - sale

    esquinas = []
    for p, sentido, parte in ((a, -1, slice(0, count)), (b, 1, slice(count, None))):
        n2 = perp(vecino[parte] * sentido)
        k = 1 + (n * n2).sum(axis=1, keepdims=True)
        inglete = unido[parte][:, None] & (k > 0.3)     # no en ángulos muy agudos
        punta = np.where(inglete, p, p + sentido * d * h)
        lado = np.where(inglete, h * (n + n2) / np.maximum(k, 0.3), n * h)
        esquinas.append((punta + lado, punta - lado))

    (a1, a2), (b1, b2) = esquinas
    c = [a1, b1, b2, a2]
    faces = np.stack([np.hstack([c[j], c[(j + 1) % 4]]) for j in range(4)],
                     axis=1).reshape(-1, 4)

    direction = faces[:, 2:] - faces[:, :2]
    length = np.maximum(np.linalg.norm(direction, axis=1), 1e-9)
    shade = 0.7 + 0.3 * np.abs(direction[:, 0]) / length
    colors = np.hstack([np.repeat(level.color / 255, 4, axis=0), shade[:, None]])
    return np.hstack([faces, colors]).astype(np.float32)
