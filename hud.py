"""HUD a pantalla completa: se dibuja con pygame y se pega encima con un pase propio."""
import math

import numpy as np
import pygame
import wgpu

from armas import ARMAS

W, H = 480, 300             # resolución baja: se escala a la ventana

WGSL = """
@group(0) @binding(0) var tex: texture_2d<f32>;
@group(0) @binding(1) var smp: sampler;
struct V { @builtin(position) p: vec4f, @location(0) uv: vec2f }
@vertex fn vs(@builtin(vertex_index) i: u32) -> V {
    let p = vec2f(f32((i << 1u) & 2u), f32(i & 2u)) * 2.0 - 1.0;
    return V(vec4f(p, 0.0, 1.0), vec2f(p.x + 1.0, 1.0 - p.y) * 0.5);
}
@fragment fn fs(v: V) -> @location(0) vec4f { return textureSample(tex, smp, v.uv); }
"""


class PaseHud:
    def __init__(self, device, fmt):
        self.device = device
        module = device.create_shader_module(code=WGSL)
        mezcla = {"src_factor": "src-alpha", "dst_factor": "one-minus-src-alpha", "operation": "add"}
        alfa = {"src_factor": "zero", "dst_factor": "one", "operation": "add"}
        self.pipeline = device.create_render_pipeline(
            layout="auto", vertex={"module": module, "entry_point": "vs"},
            fragment={"module": module, "entry_point": "fs",
                      "targets": [{"format": fmt, "blend": {"color": mezcla, "alpha": alfa}}]})
        self.tex = device.create_texture(
            size=(W, H, 1), format="rgba8unorm",
            usage=wgpu.TextureUsage.TEXTURE_BINDING | wgpu.TextureUsage.COPY_DST)
        self.group = device.create_bind_group(
            layout=self.pipeline.get_bind_group_layout(0),
            entries=[{"binding": 0, "resource": self.tex.create_view()},
                     {"binding": 1, "resource": device.create_sampler()}])

    def dibujar(self, destino, superficie):
        datos = pygame.image.tobytes(superficie, "RGBA")
        self.device.queue.write_texture(
            {"texture": self.tex}, datos, {"bytes_per_row": W * 4, "rows_per_image": H}, (W, H, 1))
        enc = self.device.create_command_encoder()
        pase = enc.begin_render_pass(color_attachments=[{
            "view": destino.create_view(), "load_op": "load", "store_op": "store"}])
        pase.set_pipeline(self.pipeline)
        pase.set_bind_group(0, self.group)
        pase.draw(3)
        pase.end()
        self.device.queue.submit([enc.finish()])


class Hud:
    def __init__(self):
        pygame.font.init()
        self.surf = pygame.Surface((W, H), pygame.SRCALPHA)
        self.chica, self.grande = pygame.font.Font(None, 22), pygame.font.Font(None, 48)

    def texto(self, t, pos, color=(255, 255, 255), fuente=None, centro=False):
        img = (fuente or self.chica).render(t, False, color)
        self.surf.blit(img, img.get_rect(center=pos) if centro else pos)

    def arma(self, jugador, t):
        """Marcadores de posición: aquí irá el arte."""
        s, atras = self.surf, int(jugador.retroceso * 120)
        x, y = W // 2 + 60 + int(math.sin(t * 2) * 3), H - 40 + atras
        if jugador.arma == "cuchillo":
            y -= atras * 4
            pygame.draw.polygon(s, (200, 205, 215), [(x - 10, y - 10), (x - 34, y - 70), (x + 6, y - 14)])
            pygame.draw.rect(s, (90, 60, 40), (x - 10, y - 14, 22, 60))
        else:
            ancho, color = dict(pistola=(18, (90, 90, 100)), escopeta=(30, (120, 80, 50)),
                                lanzador=(46, (70, 110, 70)))[jugador.arma]
            pygame.draw.polygon(s, color, [(x - ancho // 3, y - 60), (x + ancho // 3, y - 60),
                                           (x + ancho, y + 50), (x - ancho, y + 50)])
            if atras > 10:
                pygame.draw.circle(s, (255, 220, 100), (x, y - 68), ancho // 2)

    def dibujar(self, jugador, t, piso, llave, jefe=None, final=None):
        s = self.surf
        s.fill((0, 0, 0, 0))
        if jugador.golpeado:
            s.fill((180, 0, 0, int(jugador.golpeado * 300)))
        if getattr(self, "mostrar_arma", True):      # las migradas van en pase_arma.py
            self.arma(jugador, t)
        pygame.draw.circle(s, (255, 255, 255), (W // 2, H // 2), 2)
        pygame.draw.rect(s, (0, 0, 0, 170), (8, H - 36, 150, 28))
        pygame.draw.rect(s, (190, 50, 40), (14, H - 30, jugador.vida * 1.38, 16))
        self.texto(str(jugador.vida), (18, H - 29))
        a = ARMAS[jugador.arma]
        self.texto(f"{jugador.arma}  {jugador.municion[a.municion] if a.municion else '-'}", (W - 130, H - 26))
        self.texto(f"Piso {piso}" + ("  [llave]" if llave else ""), (W - 110, 8), (230, 200, 90))
        if jefe and jefe.vivo and jefe.estado != "dormido":
            pygame.draw.rect(s, (200, 30, 30), (W // 2 - 100, 26, 200 * jefe.vida / jefe.vida_max, 8))
        if final:
            s.fill((0, 0, 0, 200))
            self.texto(final, (W // 2, H // 2 - 14), fuente=self.grande, centro=True)
            self.texto("Enter: nueva partida", (W // 2, H // 2 + 22), centro=True)
        return s
