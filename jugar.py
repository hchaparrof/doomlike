"""Partida nueva.  python jugar.py [semilla]      Espacio: atacar  Q/3-6: arma  Tab: mapa"""
import random
import sys

from rendercanvas.glfw import RenderCanvas, loop

from main import H, W
from juego import Juego
from partida import Partida


def main():
    seed = int(sys.argv[1]) if len(sys.argv) > 1 else random.randrange(10**6)
    print("Semilla:", seed)
    partida = Partida(seed)
    canvas = RenderCanvas(size=(W, H), title="Raycaster wgpu",
                          update_mode="continuous", max_fps=120)
    juego = Juego(canvas, partida)
    canvas.request_draw(juego.frame)
    loop.run()


if __name__ == "__main__":
    main()
