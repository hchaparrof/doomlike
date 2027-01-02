"""Visor de armas:  python ver_arma.py [nombre]     --captura: compara los estilos en arma.png
Botones o teclas: T estilo 3D/2D, Espacio disparar, G recargar, V sin balas, C sacar,
W andar, A/D girar, R releer archivos, - y + munición.
Flechas: mover el arma. Enter: guardar esa posición en arma/<carpeta>/ajuste.json."""
import json
import sys

import pygame
import wgpu

from pase_arma import PaseArma
from vista_arma import RAIZ, VistaArma

W, H, BARRA = 960, 600, 56


class Lienzo:
    """Dibuja el arma fuera de pantalla y la devuelve como superficie de pygame."""

    def __init__(self):
        self.device = wgpu.gpu.request_adapter_sync(power_preference="high-performance").request_device_sync()
        self.tex = self.device.create_texture(
            size=(W, H, 1), format="rgba8unorm",
            usage=wgpu.TextureUsage.RENDER_ATTACHMENT | wgpu.TextureUsage.COPY_SRC)
        self.pase = PaseArma(self.device, "rgba8unorm")

    def dibujar(self, vista):
        enc = self.device.create_command_encoder()
        enc.begin_render_pass(color_attachments=[{
            "view": self.tex.create_view(), "load_op": "clear", "store_op": "store",
            "clear_value": (0.03, 0.14, 0.18, 1)}]).end()
        self.device.queue.submit([enc.finish()])
        self.pase.dibujar(self.tex, (W, H), vista, vista.tiempo)
        datos = self.device.queue.read_texture(
            {"texture": self.tex}, {"bytes_per_row": W * 4, "rows_per_image": H}, (W, H, 1))
        img = pygame.image.frombytes(bytes(datos), (W, H), "RGBA")
        pygame.draw.circle(img, (255, 255, 255), (W // 2, H // 2), 3)
        return img


def captura(nombre):
    lienzo = Lienzo()
    casos = [("reposo", 0.0), ("disparo", 0.045), ("recargar", 0.8)]
    hoja = pygame.Surface((480 * len(casos), 600))
    for fila, estilo in enumerate(("3d", "2d")):
        for col, (clip, hasta) in enumerate(casos):
            v = VistaArma()
            v.estilo = estilo
            for _ in range(150):
                v.actualizar(1 / 60, nombre, 40)
            if clip != "reposo":
                v._poner(clip)
                for _ in range(round(hasta * 200)):
                    v.actualizar(1 / 200, nombre, 40)
            img = lienzo.dibujar(v)
            hoja.blit(pygame.transform.smoothscale(img, (480, 300)), (col * 480, fila * 300))
    pygame.image.save(hoja, "arma.png")
    print("Guardado arma.png (arriba 3D, abajo 2D: reposo, disparo, recarga)")


def ventana(nombre):
    pygame.init()
    pantalla = pygame.display.set_mode((W, H + 2 * BARRA))
    pygame.display.set_caption("Visor de armas")
    fuente, reloj = pygame.font.Font(None, 26), pygame.time.Clock()
    lienzo, vista = Lienzo(), VistaArma()
    balas, andar = [40], [False]

    def disparar():
        if balas[0]:
            balas[0] -= 1
            vista.disparar()
        else:
            vista.vacio()

    def recarga():
        vista.animar_carga()

    def sumar(n):
        balas[0] = min(40, max(0, balas[0] + n))

    def mover(dx, dy):
        origen = vista.modelo.cuerpo["origen"]
        origen[0], origen[1] = origen[0] + dx, origen[1] + dy

    def guardar():
        destino = RAIZ / vista.modelo.nombre / "ajuste.json"
        destino.write_text(json.dumps(dict(origen=vista.modelo.cuerpo["origen"])), encoding="utf-8")
        print("Guardado", destino)

    flechas = {pygame.K_LEFT: (-4, 0), pygame.K_RIGHT: (4, 0), pygame.K_UP: (0, -4), pygame.K_DOWN: (0, 4)}

    botones = [
        (lambda: f"ESTILO: {vista.estilo.upper()}  (T)", pygame.K_t, vista.alternar_estilo, 210),
        (lambda: f"disparar  {balas[0]}", pygame.K_SPACE, disparar, 150),
        (lambda: "recargar (G)", pygame.K_g, recarga, 140),
        (lambda: "sin balas (V)", pygame.K_v, lambda: (balas.__setitem__(0, 0), vista.vacio()), 140),
        (lambda: "sacar (C)", pygame.K_c, lambda: vista._poner("sacar"), 110),
        (lambda: "balas -5", pygame.K_MINUS, lambda: sumar(-5), 90),
        (lambda: "balas +5", pygame.K_PLUS, lambda: sumar(5), 90),
        (lambda: "andar: " + ("sí" if andar[0] else "no"), pygame.K_w, lambda: andar.__setitem__(0, not andar[0]), 120),
    ]
    while True:
        dt = min(reloj.tick(60) / 1000, 0.05)
        zonas, x, fila = [], 10, 0
        for texto, tecla, accion, ancho in botones:
            if x + ancho > W:
                x, fila = 10, fila + 1
            zonas.append((pygame.Rect(x, H + 12 + fila * BARRA, ancho, 32), texto, tecla, accion))
            x += ancho + 10
        for ev in pygame.event.get():
            if ev.type == pygame.QUIT:
                return
            if ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
                for r, _, _, accion in zonas:
                    if r.collidepoint(ev.pos):
                        accion()
            elif ev.type == pygame.KEYDOWN:
                if ev.key in flechas:
                    mover(*flechas[ev.key])
                elif ev.key == pygame.K_RETURN:
                    guardar()
                if ev.key == pygame.K_r:
                    vista.recargar()
                for _, _, tecla, accion in zonas:
                    if ev.key == tecla:
                        accion()
        pulsadas = pygame.key.get_pressed()
        giro = (pulsadas[pygame.K_d] - pulsadas[pygame.K_a]) * 2.5 * dt
        antes = vista.clip
        vista.actualizar(dt, nombre, balas[0], 2 * dt if andar[0] else 0, giro)
        if antes == "recargar" and vista.clip == "reposo":
            balas[0] = 40
        pantalla.blit(lienzo.dibujar(vista), (0, 0))
        pantalla.fill((32, 35, 43), (0, H, W, 2 * BARRA))
        for r, texto, _, _ in zonas:
            pygame.draw.rect(pantalla, (90, 110, 150), r, border_radius=6)
            img = fuente.render(texto(), True, (240, 240, 240))
            pantalla.blit(img, img.get_rect(center=r.center))
        pygame.display.flip()


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("-")]
    (captura if "--captura" in sys.argv else ventana)(args[0] if args else "pistola")
