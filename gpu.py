"""Renderizador wgpu: compute shader para los rayos y fragment shader para pintar."""
import math
from pathlib import Path

import numpy as np
import pygame
import wgpu
from paredes import wall_data
from particulas import Particulas
from sprites import SIZE, atlas as sprite_atlas, sprite_data, LEJOS
from textures import NAMES, TEX, texture
from world import HALF

GRID = 32            # celdas por metro del mapa de zonas
SOFT = 3             # celdas por metro del mapa de color (menos = más difuminado)
MAX_WIDTH = 8192
MAX_WALLS = 8192     # caras (4 por cada línea del SVG)
OVERLAY = 230
CALADOS = {f"calado_{n}": i for i, n in enumerate(
    ("fuego", "tubos", "hojas", "abanico", "anemona", "red", "jarcia"))}
# data-material="coral_cerebro" (o "coral_cerebro_b" para el segundo color)
CORALES = {f"coral_{n}{s}": i + 4 * t for t, s in enumerate(("", "_b"))
           for i, n in enumerate(("cerebro", "estrella", "porites", "organo"))}


class Renderer:
    def __init__(self, device, fmt, fov):
        self.device, self.half_tan = device, math.tan(fov / 2)
        self.ojo = 0.5          # altura de la cámara
        self.agua = 0.25        # 0 piso, 1 techo
        self.fmt = fmt
        U = wgpu.BufferUsage
        self.uniforms = device.create_buffer(size=64, usage=U.UNIFORM | U.COPY_DST)
        self.walls = device.create_buffer(size=MAX_WALLS * 48, usage=U.STORAGE | U.COPY_DST)
        self.hits = device.create_buffer(size=MAX_WIDTH * 8 * 4, usage=U.STORAGE)
        self.soft = device.create_sampler(mag_filter="linear", min_filter="linear")
        self.sharp = device.create_sampler(address_mode_u="repeat", address_mode_v="repeat")
        self.overlay = self.make_texture((OVERLAY, OVERLAY), "rgba8unorm")
        self.cache, self.sprite_buffers = {}, {}
        self.compile()

    def compile(self):
        """Lee los .wgsl y crea los pipelines."""
        folder = Path(__file__).parent
        code = "".join((folder / name).read_text(encoding="utf-8")
                       for name in ("shaders.wgsl", "materials.wgsl", "effects.wgsl", "sprites.wgsl", "corales.wgsl", "calados.wgsl"))
        module = self.device.create_shader_module(code=code)
        self.trace = self.device.create_compute_pipeline(
            layout="auto", compute={"module": module, "entry_point": "trace"})
        self.paint = self.device.create_render_pipeline(
            layout="auto",
            vertex={"module": module, "entry_point": "vertex"},
            fragment={"module": module, "entry_point": "fragment",
                      "targets": [{"format": self.fmt}]})
        self.trace_group = self.group(self.trace, {0: self.uniforms, 1: self.walls, 2: self.hits})
        self.particulas = Particulas(self.device, self.fmt, self.hits, self.walls,
                                     self.overlay)

    def reload(self, level):
        """Recompila en caliente; si algo falla, sigue con los shaders anteriores."""
        previous = self.trace, self.paint, self.trace_group, self.cache, self.particulas
        try:
            self.compile()
            self.cache = {id(level): self.build(level)}   # valida los recursos ya
        except Exception as error:
            self.trace, self.paint, self.trace_group, self.cache, self.particulas = previous
            print(f"Error en los shaders, se conservan los anteriores:\n{error}")
            return False
        print("Shaders recargados")
        return True

    def make_texture(self, size, fmt, layers=1, mips=1):
        return self.device.create_texture(
            size=(*size, layers), format=fmt, mip_level_count=mips,
            usage=wgpu.TextureUsage.TEXTURE_BINDING | wgpu.TextureUsage.COPY_DST)

    def write(self, tex, data, mip=0):
        """data: arreglo uint8 con forma [capas, filas, columnas, canales]."""
        layers, h, w, channels = data.shape
        self.device.queue.write_texture(
            {"texture": tex, "mip_level": mip}, np.ascontiguousarray(data),
            {"bytes_per_row": w * channels, "rows_per_image": h}, (w, h, layers))

    def group(self, pipeline, resources):
        entries = []
        for binding, r in resources.items():
            if isinstance(r, wgpu.GPUBuffer):
                r = {"buffer": r, "offset": 0, "size": r.size}
            entries.append({"binding": binding, "resource": r})
        return self.device.create_bind_group(
            layout=pipeline.get_bind_group_layout(0), entries=entries)

    def names(self, level):
        """Texturas del nivel: las fijas más las que pidan zonas y paredes."""
        used = {n for z in level.zones for n in z[1:]} | set(filter(None, level.material))
        return NAMES + sorted(used - set(NAMES) - set(CORALES) - set(CALADOS) - {"solido"})

    def build(self, level):
        """Texturas de un nivel (se crean una sola vez)."""
        names = self.names(level)
        atlas = np.stack([texture(n) for n in names]).astype(np.float32)

        light = atlas.mean(axis=3)
        light = np.clip(light / light.mean(axis=(1, 2), keepdims=True) * 128, 0, 255)
        mip = light.transpose(0, 2, 1)                     # [capa, y, x]
        levels = int(math.log2(TEX)) + 1
        detail = self.make_texture((TEX, TEX), "r8unorm", len(names), levels)
        for i in range(levels):
            self.write(detail, mip.astype(np.uint8)[..., None], i)
            if i < levels - 1:                             # siguiente mipmap: media 2x2
                n, h, w = mip.shape
                mip = mip.reshape(n, h // 2, 2, w // 2, 2).mean(axis=(2, 4))

        limit = np.ceil(np.vstack([level.a, level.b]).max(axis=0) * GRID).astype(int) + 1
        maps = [pygame.Surface(limit.tolist(), depth=24) for _ in range(2)]
        for surface, default in zip(maps, ("piedra", "madera")):
            surface.fill((names.index(default), 0, 0))
        for points, *zone_names in level.zones:
            for surface, name in zip(maps, zone_names):
                pygame.draw.polygon(surface, (names.index(name), 0, 0),
                                    [(p * GRID).tolist() for p in points])
        for p in level.portals:
            pygame.draw.circle(maps[0], (names.index("portal"), 0, 0),
                               (p["pos"] * GRID).tolist(), p["radius"] * GRID)
        ids = [pygame.surfarray.array3d(m)[..., 0].T for m in maps]
        zones = self.make_texture(tuple(limit.tolist()), "rg8unorm")
        self.write(zones, np.dstack(ids)[None])

        palette = atlas.mean(axis=(1, 2)).astype(np.uint8)
        small = tuple(np.maximum(limit * SOFT // GRID, 2).tolist())
        colors = []
        for layer in ids:
            surf = pygame.surfarray.make_surface(palette[layer.T])
            colors.append(pygame.surfarray.array3d(
                pygame.transform.smoothscale(surf, small)).transpose(1, 0, 2))
        rgb = np.vstack(colors)
        rgba = np.dstack([rgb, np.full(rgb.shape[:2], 255, np.uint8)])
        tint = self.make_texture((small[0], small[1] * 2), "rgba8unorm")
        self.write(tint, rgba[None])

        images = sprite_atlas(level)
        sprite_tex = self.make_texture((SIZE, SIZE), "rgba8unorm", len(images))
        self.write(sprite_tex, images)
        if id(level) not in self.sprite_buffers:
            usage = wgpu.BufferUsage.STORAGE | wgpu.BufferUsage.COPY_DST
            self.sprite_buffers[id(level)] = self.device.create_buffer(
                size=sprite_data(level).nbytes, usage=usage)

        return self.group(self.paint, {
            0: self.uniforms, 1: self.walls, 3: self.hits,
            4: zones.create_view(), 5: tint.create_view(),
            6: detail.create_view(dimension="2d-array"),
            7: self.soft, 8: self.sharp, 9: self.overlay.create_view(),
            10: self.sprite_buffers[id(level)],
            11: sprite_tex.create_view(dimension="2d-array")})


    def draw(self, target, size, level, pos, angle, minimap=None, time=0.0, effects=0):
        if id(level) not in self.cache:
            self.cache[id(level)] = self.build(level)
        walls =wall_data(level)
        # walls = self.wall_data(level)
        names, doors = self.names(level), set(level.doors)
        info = np.array([[-100 - CALADOS[m] if m in CALADOS else -2 - CORALES[m] if m in CORALES else names.index(m) if m else -1, i in doors, 1 if m in CALADOS else {"coral": 1, "vacio": 2, "solido": 2}.get(m, 0), h]
                         for i, (m, h) in enumerate(zip(level.material, level.alto))], np.float32)
        walls = np.hstack([walls, np.repeat(info, 4, axis=0)]).astype(np.float32)
        medio, radio = (level.a + level.b) / 2, np.linalg.norm(level.b - level.a, axis=1) / 2
        walls = walls[np.repeat(np.linalg.norm(medio - pos, axis=1) - radio < LEJOS, 4)]
        if not len(walls):
            walls = np.zeros((4, 12), np.float32)
        if len(walls) > MAX_WALLS:
            raise ValueError("Demasiadas paredes: sube MAX_WALLS")
        queue = self.device.queue
        queue.write_buffer(self.walls, 0, walls)
        portal = level.portals[0]["pos"] if level.portals else (-1000, -1000)
        header = np.array([*size, *pos, angle, self.half_tan, 0, GRID,
                           *portal, time, 0, self.agua, self.ojo, 0, 0], np.float32)
        header.view(np.uint32)[[6, 11]] = len(walls), effects
        queue.write_buffer(self.uniforms, 0, header)
        pixels = (np.frombuffer(pygame.image.tobytes(minimap, "RGBA"), np.uint8)
                  if minimap else np.zeros(OVERLAY * OVERLAY * 4, np.uint8))
        self.write(self.overlay, pixels.reshape(1, OVERLAY, OVERLAY, 4))

        queue.write_buffer(self.sprite_buffers[id(level)], 0, sprite_data(level, pos))

        encoder = self.device.create_command_encoder()
        compute = encoder.begin_compute_pass()
        compute.set_pipeline(self.trace)
        compute.set_bind_group(0, self.trace_group)
        compute.dispatch_workgroups((min(size[0], MAX_WIDTH) + 63) // 64)
        compute.end()
        render = encoder.begin_render_pass(color_attachments=[{
            "view": target.create_view(), "load_op": "clear", "store_op": "store",
            "clear_value": (0, 0, 0, 1)}])
        render.set_pipeline(self.paint)
        render.set_bind_group(0, self.cache[id(level)])
        render.draw(3)
        render.end()
        self.particulas.agua = self.agua
        self.particulas.ojo = self.ojo
        self.particulas.encode(encoder, target.create_view(), size, level, pos, angle,
                               time, self.half_tan)
        queue.submit([encoder.finish()])
