"""Pase wgpu del arma, a resolución de ventana: va entre la escena y el HUD."""
from pathlib import Path

import numpy as np
import wgpu

from vista_arma import TEX

MAX_PIEZAS, MAX_MOTAS = 64, 200


class PaseArma:
    def __init__(self, device, fmt):
        self.device, self.fmt = device, fmt
        U = wgpu.BufferUsage
        self.uniforms = device.create_buffer(size=48, usage=U.UNIFORM | U.COPY_DST)
        self.piezas = device.create_buffer(size=MAX_PIEZAS * 64, usage=U.STORAGE | U.COPY_DST)
        self.motas = device.create_buffer(size=MAX_MOTAS * 16, usage=U.STORAGE | U.COPY_DST)
        self.smp = device.create_sampler(mag_filter="linear", min_filter="linear")
        self.cache, self.version = {}, None

    def _crear(self, modelo):
        casos = "".join(f"        case {i}u: {{ return fx_{n}(uv, valor, base); }}\n"
                        for n, i in modelo.efectos.items())
        bloque = (modelo.wgsl + "\nfn aplicar_fx(id: u32, uv: vec2f, valor: f32, base: vec4f) -> vec4f {\n"
                  "    switch id {\n" + casos + "        default: { return vec4f(0.0); }\n    }\n}\n")
        code = (Path(__file__).parent / "vista_arma.wgsl").read_text(encoding="utf-8")
        module = self.device.create_shader_module(code=code.replace("// <efectos>\n", bloque, 1))
        mezcla = {"src_factor": "one", "dst_factor": "one-minus-src-alpha", "operation": "add"}
        destino = [{"format": self.fmt, "blend": {"color": mezcla, "alpha": mezcla}}]
        capas = len(modelo.atlas)
        tex = self.device.create_texture(
            size=(TEX, TEX, capas), format="rgba8unorm",
            usage=wgpu.TextureUsage.TEXTURE_BINDING | wgpu.TextureUsage.COPY_DST)
        self.device.queue.write_texture(
            {"texture": tex}, np.ascontiguousarray(modelo.atlas),
            {"bytes_per_row": TEX * 4, "rows_per_image": TEX}, (TEX, TEX, capas))
        buf = lambda b: {"buffer": b, "offset": 0, "size": b.size}
        res = []
        for vs, fs, recursos in (
                ("vs", "fs", {0: buf(self.uniforms), 1: buf(self.piezas),
                              2: tex.create_view(dimension="2d-array"), 3: self.smp}),
                ("vs_p", "fs_p", {0: buf(self.uniforms), 4: buf(self.motas)})):
            p = self.device.create_render_pipeline(
                layout="auto", vertex={"module": module, "entry_point": vs},
                fragment={"module": module, "entry_point": fs, "targets": destino})
            g = self.device.create_bind_group(
                layout=p.get_bind_group_layout(0),
                entries=[{"binding": i, "resource": r} for i, r in recursos.items()])
            res.append((p, g))
        return res

    def dibujar(self, destino, size, vista, time, ambiente=(0.5, 0.7, 0.75), agua=0.25):
        modelo = vista.modelo
        if not modelo:
            return
        if vista.version != self.version:
            self.cache, self.version = {}, vista.version
        if modelo.nombre not in self.cache:
            try:
                self.cache[modelo.nombre] = self._crear(modelo)
            except Exception as error:
                print(f"Shaders del arma '{modelo.nombre}':", error)
                self.cache[modelo.nombre] = None
        if not self.cache[modelo.nombre]:
            return
        piezas, motas = vista.instancias()[:MAX_PIEZAS], vista.datos_particulas()[:MAX_MOTAS]
        boca = vista.punto("boca")
        q = self.device.queue
        q.write_buffer(self.uniforms, 0, np.array(
            [*size, time, vista.destello, *ambiente, agua, *boca, vista.lag[0] / 300, 0], np.float32))
        q.write_buffer(self.piezas, 0, piezas)
        if len(motas):
            q.write_buffer(self.motas, 0, motas)
        enc = self.device.create_command_encoder()
        pase = enc.begin_render_pass(color_attachments=[{
            "view": destino.create_view(), "load_op": "load", "store_op": "store"}])
        (p, g), (pp, gp) = self.cache[modelo.nombre]
        pase.set_pipeline(p)
        pase.set_bind_group(0, g)
        pase.draw(6, len(piezas))
        if len(motas):
            pase.set_pipeline(pp)
            pase.set_bind_group(0, gp)
            pase.draw(6, len(motas))
        pase.end()
        q.submit([enc.finish()])
