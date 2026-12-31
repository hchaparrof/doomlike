"""Raycaster estilo Wolfenstein 3D con mapas SVG, renderizado con wgpu."""
import math
import sys
import time
from pathlib import Path

import numpy as np
import pygame
import wgpu
from rendercanvas.glfw import RenderCanvas, loop

import enemigos
from audio import Audio
from gpu import OVERLAY, Renderer
from world import World, floor_at, move

W, H = 960, 600
FOV = math.radians(66)
ZANCADA = 1.1           # metros entre pisadas


def draw_minimap(screen, level, pos, angle):
    points = np.vstack([level.a, level.b])
    low, high = points.min(axis=0), points.max(axis=0)
    zoom = 200 / max(high - low)
    to_screen = lambda p: ((p - low) * zoom + 10).tolist()
    screen.fill((0, 0, 0, 180), (5, 5, *((high - low) * zoom + 10)))
    for a, b, color in zip(level.a, level.b, level.color):
        pygame.draw.line(screen, color.tolist(), to_screen(a), to_screen(b), 2)
    heading = pos + 0.6 * np.array([math.cos(angle), math.sin(angle)])
    pygame.draw.line(screen, (255, 255, 0), to_screen(pos), to_screen(heading), 2)
    pygame.draw.circle(screen, (255, 255, 0), to_screen(pos), 3)


class Game:
    def __init__(self, canvas, path):
        self.canvas = canvas
        adapter = wgpu.gpu.request_adapter_sync(power_preference="high-performance")
        print("GPU:", adapter.info["device"], "-", adapter.info["backend_type"])
        device = adapter.request_device_sync()
        self.context = canvas.get_context("wgpu")
        fmt = self.context.get_preferred_format(adapter).removesuffix("-srgb")
        self.context.configure(device=device, format=fmt)
        self.renderer = Renderer(device, fmt, FOV)
        self.world = World(path)
        self.pos, self.angle = self.world.level.start.copy(), self.world.level.angle
        self.keys, self.minimap = set(), True
        self.ojo = 0.5
        self.effects, self.start = 0, time.perf_counter()
        self.overlay = pygame.Surface((OVERLAY, OVERLAY), pygame.SRCALPHA)
        self.last = self.since = time.perf_counter()
        self.frames = 0
        self.audio = Audio()
        self.sounded_level, self.walked, self.paused = None, 0.0, False
        canvas.add_event_handler(self.on_key, "key_down", "key_up")

    def on_key(self, event):
        key = event["key"].lower()
        if event["event_type"] == "key_up":
            self.keys.discard(key)
            return
        if key not in self.keys:           # ignora la autorrepetición
            if key == "e" and not self.paused:
                self.world.use(self.pos, self.angle)
            elif key == "r":
                self.renderer.reload(self.world.level)
            elif key == "m":
                self.minimap = not self.minimap
            elif key in ("1", "2"):
                self.effects ^= int(key)      # activa o desactiva el efecto
            elif key == "p":
                self.paused = not self.paused
                self.audio.mix("pausa" if self.paused else "normal", 0.3)
                self.audio.play("clic")
            elif key in ("[", "]"):
                step = 0.1 if key == "]" else -0.1
                self.audio.set_volumen("master", self.audio.volumen["master"] + step)
                self.audio.guardar_ajustes()
                self.audio.play("clic")
            elif key == "escape":
                self.canvas.close()
        self.keys.add(key)

    def update(self, dt):
        def down(*names):
            return any(n in self.keys for n in names)

        self.angle += (down("arrowright") - down("arrowleft")) * 2.5 * dt
        forward = np.array([math.cos(self.angle), math.sin(self.angle)])
        right = np.array([-forward[1], forward[0]])
        step = (forward * (down("w", "arrowup") - down("s", "arrowdown"))
                + right * (down("d") - down("a")))
        meta = 0.3 if down("control", "v") else 0.5          # agacharse
        self.ojo += min(max(meta - self.ojo, -1.5 * dt), 1.5 * dt)
        self.renderer.ojo = enemigos.ALTURA_OJO = self.ojo
        if step.any():
            old = self.pos
            self.pos = move(self.world.level, self.pos, step / np.linalg.norm(step) * (3 if self.ojo > 0.4 else 1.6) * dt)
            self.footsteps(np.linalg.norm(self.pos - old))
        self.world.update(dt, self.pos)
        self.pos, self.angle = self.world.teleport(self.pos, self.angle)

    def footsteps(self, distance):
        self.walked += distance          # contra una pared no avanza: no suena
        if self.walked < ZANCADA:
            return
        self.walked = 0.0
        name = "paso_" + floor_at(self.world.level, self.pos)
        if name not in ("paso_piedra", "paso_madera", "paso_baldosa", "paso_pasto"):
            name = "paso_piedra"
        self.audio.play(name)

    def update_audio(self, dt):
        level = self.world.level
        if level is not self.sounded_level:      # sala nueva
            self.sounded_level = level
            self.audio.stop_posicionales()
            for i, portal in enumerate(level.portals):
                self.audio.loop(f"portal{i}", "portal", pos=portal["pos"])
            grass = floor_at(level, self.pos) == "pasto"
            self.audio.ambient("viento" if grass else "cueva")
        for name, pos in self.world.events:
            self.audio.play(name, pos=pos)
        self.world.events.clear()
        self.audio.update(dt, self.pos, self.angle, level)

    def frame(self):
        now = time.perf_counter()
        dt = min(now - self.last, 0.05)
        self.last = now
        if not self.paused:
            self.update(dt)
        self.update_audio(dt)
        level = self.world.level
        minimap = None
        if self.minimap:
            self.overlay.fill((0, 0, 0, 0))
            draw_minimap(self.overlay, level, self.pos, self.angle)
            minimap = self.overlay
        target = self.context.get_current_texture()
        self.renderer.draw(target, target.size[:2], level, self.pos, self.angle, minimap,
                           now - self.start, self.effects)
        self.frames += 1
        if now - self.since >= 0.5:
            fps = self.frames / (now - self.since)
            self.canvas.set_title(
                f"Raycaster wgpu - {self.world.path.name} - {fps:.0f} FPS"
                f" - vol {self.audio.volumen['master']:.0%} - {self.audio.activas()} voces"
                + (" - PAUSA" if self.paused else ""))
            self.since, self.frames = now, 0


def main():
    default = Path(__file__).parent / "maps" / "nivel1.svg"
    canvas = RenderCanvas(size=(W, H), title="Raycaster wgpu",
                          update_mode="continuous", max_fps=120)
    game = Game(canvas, Path(sys.argv[1] if len(sys.argv) > 1 else default))
    canvas.request_draw(game.frame)
    loop.run()


if __name__ == "__main__":
    main()
