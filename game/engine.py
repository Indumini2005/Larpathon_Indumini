"""The App object: owns the window, save data, audio, effects and the current scene.

The game is designed at 960x540. In the browser the screen is made as wide as the
window's shape needs; the game is drawn centred and the extra space at the sides is
filled with a blurred, darkened copy of the game (an "ambient" letterbox), so the
whole window is used. Mouse positions are shifted so scenes never notice.
"""
import pygame

import save as savemod
import intro
import ui
from audio import Audio
from fx import FX
from settings import WIDTH, HEIGHT, DIM

_real_get_pos = pygame.mouse.get_pos


class App:
    def __init__(self, screen):
        self.canvas = pygame.Surface((WIDTH, HEIGHT)).convert()
        self.save = savemod.load()
        self.audio = Audio()
        self.audio.muted = bool(self.save.get("muted"))
        self.fx = FX()
        self.fade = 1.0
        self.running = True
        self.offset_x = 0
        self.set_screen(screen)
        app = self
        pygame.mouse.get_pos = lambda: (_real_get_pos()[0] - app.offset_x, _real_get_pos()[1])
        self.scene = intro.IntroScene(self)

    def set_screen(self, screen):
        self.screen = screen
        sw, sh = screen.get_size()
        self.offset_x = max(0, (sw - WIDTH) // 2)
        self._black = pygame.Surface((sw, sh)).convert()
        self._black.fill((0, 0, 0))
        self._ambient = None
        self._ambient_tick = 0
        self._shade = pygame.Surface((sw, sh)).convert()
        self._shade.fill((2, 6, 14))
        self._shade.set_alpha(120)
        self._edge = pygame.Surface((28, sh), pygame.SRCALPHA)
        for x in range(28):
            pygame.draw.line(self._edge, (0, 0, 0, int(130 * (1 - x / 28) ** 2)), (x, 0), (x, sh))
        self._edge_left = pygame.transform.flip(self._edge, True, False)    # made once, not per frame

    def change(self, scene):
        self.scene = scene
        self.fx.clear()
        self.fade = 1.0

    def persist(self):
        savemod.save(self.save)

    def handle(self, e):
        if e.type == pygame.KEYDOWN and e.key == pygame.K_F11 and not savemod.WEB:
            try:
                pygame.display.toggle_fullscreen()
            except Exception:
                pass
            return
        if (e.type == pygame.KEYDOWN and e.key == pygame.K_m
                and not getattr(self.scene, "text_input", False)):
            self.audio.muted = not self.audio.muted
            self.save["muted"] = self.audio.muted
            self.persist()
            return
        if self.offset_x and e.type in (pygame.MOUSEBUTTONDOWN, pygame.MOUSEBUTTONUP, pygame.MOUSEMOTION):
            d = dict(e.dict)
            d["pos"] = (e.pos[0] - self.offset_x, e.pos[1])
            e = pygame.event.Event(e.type, d)
        self.scene.handle(e)

    def update(self, dt):
        self.audio.step()
        self.scene.update(dt)
        self.fx.update(dt)
        self.fade = max(0.0, self.fade - dt * 4.0)

    def draw_ambient(self):
        """Blurred, darkened copy of the game behind it, filling the side margins."""
        self._ambient_tick = (self._ambient_tick + 1) % 3
        if self._ambient is None or self._ambient_tick == 0:
            small = pygame.transform.smoothscale(self.canvas, (32, 18))
            big = pygame.transform.smoothscale(small, self.screen.get_size())
            big.blit(self._shade, (0, 0))
            self._ambient = big
        self.screen.blit(self._ambient, (0, 0))

    def draw(self):
        self.scene.draw(self.canvas)
        self.fx.draw(self.canvas)
        if self.audio.muted:
            ui.text(self.canvas, "MUTED (M)", (WIDTH - 8, HEIGHT - 6), 14, DIM, "bottomright")
        ox, oy = self.fx.offset()
        if self.offset_x:
            self.draw_ambient()
            self.screen.blit(self._edge_left, (self.offset_x - 28, 0))
            self.screen.blit(self._edge, (self.offset_x + WIDTH, 0))
        elif ox or oy:
            self.screen.fill((0, 0, 0))
        self.screen.blit(self.canvas, (self.offset_x + int(ox), int(oy)))
        ui.vignette(self.screen)
        if self.fade > 0:
            self._black.set_alpha(int(255 * self.fade))
            self.screen.blit(self._black, (0, 0))
