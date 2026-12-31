"""Sistema de partículas por GPU. La CPU solo dice dónde y cuántas nacen.

    renderer.particulas.emitir("tinta", pos)        # pos: (x, y) en metros
"""
from pathlib import Path

import numpy as np
import wgpu

TOTAL = 10496               # múltiplo de 64
SITUADAS = 4992             # ambiente + krill + luz + cascadas (igual que en el .wgsl)
AMBIENTE = 1536             # nieve marina y plancton (igual que en el .wgsl)
MAX_EMISORES = 64
POR_BANCO = 384             # igual que en el .wgsl
MAX_BANCOS = 3
TIPOS = dict(burbuja=2, tinta=3, sedimento=4, chispa=5, brasa=6, portal=7, estela=8, sangre=9)
CANTIDAD = dict(burbuja=10, tinta=70, sedimento=14, chispa=28, brasa=1, portal=1, estela=2, sangre=45)
ALTURA = dict(burbuja=.2, tinta=.3, sedimento=.05, chispa=.45, brasa=.72, portal=.03, estela=.45, sangre=.3)
EMISOR = np.dtype([("pos", "f4", 3), ("tipo", "u4"), ("dir", "f4", 3), ("inicio", "u4"),
                   ("cuantos", "u4"), ("r", "u4", 3)])


class Particulas:
    def __init__(self, device, fmt, hits, walls, overlay):
        self.device = device
        U = wgpu.BufferUsage
        self.uniforms = device.create_buffer(size=288, usage=U.UNIFORM | U.COPY_DST)
        self.buffer = device.create_buffer(size=TOTAL * 48, usage=U.STORAGE | U.COPY_DST)
        self.emisores = device.create_buffer(size=MAX_EMISORES * EMISOR.itemsize,
                                             usage=U.STORAGE | U.COPY_DST)
        code = "".join((Path(__file__).parent / n).read_text(encoding="utf-8")
                       for n in ("particulas.wgsl", "calados.wgsl"))
        module = device.create_shader_module(code=code)
        self.calculo = device.create_compute_pipeline(
            layout="auto", compute={"module": module, "entry_point": "simular"})
        mezcla = {"src_factor": "one", "dst_factor": "one-minus-src-alpha", "operation": "add"}
        self.pintura = device.create_render_pipeline(
            layout="auto", vertex={"module": module, "entry_point": "vs"},
            fragment={"module": module, "entry_point": "fs",
                      "targets": [{"format": fmt, "blend": {"color": mezcla, "alpha": mezcla}}]})

        def grupo(pipeline, recursos):
            entradas = [{"binding": i, "resource": {"buffer": r, "offset": 0, "size": r.size}
                         if isinstance(r, wgpu.GPUBuffer) else r} for i, r in recursos.items()]
            return device.create_bind_group(layout=pipeline.get_bind_group_layout(0),
                                            entries=entradas)

        self.g_calculo = grupo(self.calculo, {0: self.uniforms, 1: self.buffer, 2: self.emisores})
        self.g_pintura = grupo(self.pintura, {0: self.uniforms, 3: self.buffer, 4: hits,
                                              5: walls, 6: overlay.create_view()})
        self.cortina = device.create_render_pipeline(
            layout="auto", vertex={"module": module, "entry_point": "vs_cortina"},
            fragment={"module": module, "entry_point": "fs_cortina",
                      "targets": [{"format": fmt, "blend": {"color": mezcla, "alpha": mezcla}}]})
        self.g_cortina = grupo(self.cortina, {0: self.uniforms, 4: hits, 5: walls,
                                              6: overlay.create_view()})
        self.nivel, self.antes, self.cuadro = None, None, 0
        self.cola, self.cursor, self.resto = [], 0, {}
        self.bancos = []        # (x, y, altura, fracción, vx, vy, susto)
        self.ojo = 0.5
        self.agua = 0.25        # superficie (0 suelo, 1 techo): igual que en effects.wgsl

    def emitir(self, tipo, pos, z=None, cantidad=None, direccion=(0, 0, 0)):
        if len(self.cola) < MAX_EMISORES:
            n = CANTIDAD[tipo] if cantidad is None else cantidad
            self.cola.append((tipo, (pos[0], pos[1], ALTURA[tipo] if z is None else z),
                              direccion, n))

    def _continuo(self, clave, tipo, pos, por_segundo, dt):
        """Fuentes permanentes: acumula fracciones hasta tener partículas enteras."""
        total = self.resto.get(clave, 0.0) + por_segundo * dt
        self.resto[clave] = total % 1
        if total >= 1:
            self.emitir(tipo, pos, cantidad=int(total))

    def _fuentes(self, level, viewer, dt):
        for i, p in enumerate(level.portals):
            if p["radius"] > 0 and np.linalg.norm(p["pos"] - viewer) < 12:
                self._continuo(("portal", i), "portal", p["pos"], 40, dt)
        for i, s in enumerate(level.sprites):
            if s["name"] == "obj_esponja_tubo" and np.linalg.norm(s["pos"] - viewer) < 8:
                self._continuo(("esponja", i), "burbuja", s["pos"], 0.5, dt)
            if s["name"] == "lampara" and np.linalg.norm(s["pos"] - viewer) < 12:
                self._continuo(("brasa", i), "brasa", s["pos"], 7, dt)

    @staticmethod
    def _sitios(level, viewer):
        """Los 4 huecos de cielo y las 4 cascadas más cercanos, como (x0, y0, x1, y1)."""
        huecos = []
        if any(z[2] != "cielo" for z in level.zones):     # a cielo abierto no hay rayos
            huecos = [np.concatenate([np.min(z[0], axis=0), np.max(z[0], axis=0)])
                      for z in level.zones if z[2] == "cielo"]
        cortinas = [np.concatenate(c) for c in getattr(level, "cascadas", [])]
        datos, cuantas = np.zeros((2, 4, 4), np.float32), [0, 0, 0, 0]
        for k, lista in enumerate((huecos, cortinas)):
            lista.sort(key=lambda r: np.linalg.norm((r[:2] + r[2:]) / 2 - viewer))
            cuantas[k] = len(lista[:4])
            if lista:
                datos[k, :cuantas[k]] = lista[:4]
        return datos, np.array(cuantas, np.float32)

    def encode(self, encoder, vista, size, level, pos, angle, time, half_tan):
        queue = self.device.queue
        if level is not self.nivel:             # sala nueva: se borra todo
            self.nivel = level
            self.cola.clear()
            self.resto.clear()
            queue.write_buffer(self.buffer, 0, np.zeros(TOTAL * 12, np.float32))
        dt = 0.0 if self.antes is None else min(max(time - self.antes, 0.0), 0.05)
        self.antes = time
        self.cuadro += 1
        self._fuentes(level, pos, dt)

        datos = np.zeros(MAX_EMISORES, EMISOR)
        libres = TOTAL - SITUADAS
        for i, (tipo, p, direccion, n) in enumerate(self.cola):
            datos[i] = (p, TIPOS[tipo], direccion, self.cursor, n, 0)
            self.cursor = (self.cursor + n) % libres
        queue.write_buffer(self.emisores, 0, datos)
        cabecera = np.array([*size, *pos, angle, half_tan, time, dt, 0, 0, self.agua, self.ojo], np.float32)
        cabecera.view(np.uint32)[[8, 9]] = len(self.cola), self.cuadro
        bancos = np.zeros((2, MAX_BANCOS, 4), np.float32)
        for i, b in enumerate(self.bancos[:MAX_BANCOS]):
            bancos[0, i], bancos[1, i, :3] = b[:4], b[4:]
        sitios, cuantas = self._sitios(level, pos)
        queue.write_buffer(self.uniforms, 0, np.concatenate(
            [cabecera, bancos.ravel(), sitios.ravel(), cuantas]))
        self.cola.clear()

        paso = encoder.begin_compute_pass()
        paso.set_pipeline(self.calculo)
        paso.set_bind_group(0, self.g_calculo)
        paso.dispatch_workgroups(TOTAL // 64)
        paso.end()
        paso = encoder.begin_render_pass(color_attachments=[{
            "view": vista, "load_op": "load", "store_op": "store"}])
        if cuantas[1]:
            paso.set_pipeline(self.cortina)
            paso.set_bind_group(0, self.g_cortina)
            paso.draw(3, int(cuantas[1]))
        paso.set_pipeline(self.pintura)
        paso.set_bind_group(0, self.g_pintura)
        paso.draw(6, TOTAL)
        paso.end()
