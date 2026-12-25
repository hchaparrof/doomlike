"""Partida nueva: cada arranque llena los cascarones de forma distinta.

    python jugar.py            # semilla al azar
    python jugar.py 1234       # repite una partida
"""
import random
import sys

from rendercanvas.glfw import RenderCanvas, loop

from llenar import generar
from main import H, W, Game


def main():
    seed = int(sys.argv[1]) if len(sys.argv) > 1 else random.randrange(10**6)
    print("Semilla:", seed)
    niveles = generar(seed)
    inicio = next(iter(niveles))

    canvas = RenderCanvas(size=(W, H), title="Raycaster wgpu",
                          update_mode="continuous", max_fps=120)
    game = Game(canvas, inicio)
    # Las salas generadas entran a la caché del mundo; nada se escribe en disco
    for ruta, nivel in niveles.items():
        doors = [dict(i=i, end=nivel.b[i].copy(), open=0.0, opening=False)
                 for i in nivel.doors]
        game.world.cache[ruta] = nivel, doors
    game.world.load(inicio)
    game.pos, game.angle = game.world.level.start.copy(), game.world.level.angle
    canvas.request_draw(game.frame)
    loop.run()


if __name__ == "__main__":
    main()
