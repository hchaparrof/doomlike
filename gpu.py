"""Renderizador wgpu: compute shader para los rayos y fragment shader para pintar."""
import math
from pathlib import Path

import numpy as np
import pygame
import wgpu

from textures import NAMES, TEX, texture
from world import HALF

GRID = 32            # celdas por metro del mapa de zonas
SOFT = 3             # celdas por metro del mapa de color (menos = más difuminado)
MAX_WIDTH = 8192
MAX_WALLS = 4096     # caras (4 por cada línea del SVG)
OVERLAY = 230


class Renderer:
    def __init__(self, device, fmt, fov):
        self.device, self.half_tan = device, math.tan(fov / 2)
        self.fmt = fmt
        U = wgpu.BufferUsage
        self.uniforms = device.create_buffer(size=48, usage=U.UNIFORM | U.COPY_DST)
        self.walls = device.create_buffer(size=MAX_WALLS * 32, usage=U.STORAGE | U.COPY_DST)
        self.hits = device.create_buffer(size=MAX_WIDTH * 8, usage=U.STORAGE)
        self.soft = device.create_sampler(mag_filter="linear", min_filter="linear")
        self.sharp = device.create_sampler(address_mode_u="repeat", address_mode_v="repeat")
        self.overlay = self.make_texture((OVERLAY, OVERLAY), "rgba8unorm")
        self.cache = {}
        self.compile()

    def compile(self):
        """Lee los .wgsl y crea los pipelines."""
        folder = Path(__file__).parent
        code = "".join((folder / name).read_text(encoding="utf-8")
                       for name in ("shaders.wgsl", "effects.wgsl"))
        module = self.device.create_shader_module(code=code)
        self.trace = self.device.create_compute_pipeline(
            layout="auto", compute={"module": module, "entry_point": "trace"})
        self.paint = self.device.create_render_pipeline(
            layout="auto",
            vertex={"module": module, "entry_point": "vertex"},
            fragment={"module": module, "entry_point": "fragment",
                      "targets": [{"format": self.fmt}]})
        self.trace_group = self.group(self.trace, {0: self.uniforms, 1: self.walls, 2: self.hits})

    def reload(self, level):
        """Recompila en caliente; si algo falla, sigue con los shaders anteriores."""
        previous = self.trace, self.paint, self.trace_group, self.cache
        try:
            self.compile()
            self.cache = {id(level): self.build(level)}   # valida los recursos ya
        except Exception as error:
            self.trace, self.paint, self.trace_group, self.cache = previous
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

    def build(self, level):
        """Texturas de un nivel (se crean una sola vez)."""
        names = NAMES + sorted({n for z in level.zones for n in z[1:]} - set(NAMES))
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

        return self.group(self.paint, {
            0: self.uniforms, 1: self.walls, 3: self.hits,
            4: zones.create_view(), 5: tint.create_view(),
            6: detail.create_view(dimension="2d-array"),
            7: self.soft, 8: self.sharp, 9: self.overlay.create_view()})

    def wall_data(self, level):
        """Cada línea se vuelve un prisma de 4 caras alrededor de su eje."""
        edge = level.b - level.a
        along = edge / np.linalg.norm(edge, axis=1, keepdims=True)
        half = np.full((len(edge), 1), HALF)
        half[level.doors] *= 0.6
        side = np.stack([-along[:, 1], along[:, 0]], axis=1) * half
        a, b = level.a - along * half, level.b + along * half
        corners = [a + side, b + side, b - side, a - side]
        faces = np.stack([np.hstack([corners[i], corners[(i + 1) % 4]])
                          for i in range(4)], axis=1).reshape(-1, 4)
        direction = faces[:, 2:] - faces[:, :2]
        shade = 0.7 + 0.3 * np.abs(direction[:, 0]) / np.linalg.norm(direction, axis=1)
        colors = np.hstack([np.repeat(level.color / 255, 4, axis=0), shade[:, None]])
        return np.hstack([faces, colors]).astype(np.float32)

    def draw(self, target, size, level, pos, angle, minimap=None, time=0.0, effects=0):
        if id(level) not in self.cache:
            self.cache[id(level)] = self.build(level)
        walls = self.wall_data(level)
        if len(walls) > MAX_WALLS:
            raise ValueError("Demasiadas paredes: sube MAX_WALLS")
        queue = self.device.queue
        queue.write_buffer(self.walls, 0, walls)
        portal = level.portals[0]["pos"] if level.portals else (-1000, -1000)
        header = np.array([*size, *pos, angle, self.half_tan, 0, GRID,
                           *portal, time, 0], np.float32)
        header.view(np.uint32)[[6, 11]] = len(walls), effects
        queue.write_buffer(self.uniforms, 0, header)
        pixels = (np.frombuffer(pygame.image.tobytes(minimap, "RGBA"), np.uint8)
                  if minimap else np.zeros(OVERLAY * OVERLAY * 4, np.uint8))
        self.write(self.overlay, pixels.reshape(1, OVERLAY, OVERLAY, 4))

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
        queue.submit([encoder.finish()])
