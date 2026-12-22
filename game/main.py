"""AquaDay entry point.

Desktop:  python game/main.py   (resizable window, F11 = fullscreen)
Browser:  python build.py, then python -m server

pygbag needs an async main loop that awaits asyncio.sleep(0) every frame.
"""
import asyncio
import sys

import pygame

from settings import WIDTH, HEIGHT, FPS, TITLE

WEB = sys.platform == "emscripten"
MAX_WIDTH = 1800          # widest screen we'll make for very wide windows


def browser_width():
    """Screen width (at 540 px tall) that matches the browser window's shape."""
    try:
        import platform as webplatform
        iw, ih = int(webplatform.window.innerWidth), int(webplatform.window.innerHeight)
        if iw > 0 and ih > 0:
            return max(WIDTH, min(MAX_WIDTH, int(round(HEIGHT * iw / ih))))
    except Exception:
        pass
    return WIDTH


def refit_browser(screen):
    """Re-make the screen if the browser window changed shape. Returns the screen."""
    want = browser_width()
    if abs(want - screen.get_width()) <= 6:
        return screen
    try:
        screen = pygame.display.set_mode((want, HEIGHT))
        import platform as webplatform
        webplatform.window.window_resize()
    except Exception:
        pass
    return screen


async def main():
    pygame.mixer.pre_init(22050, -16, 1, 512)
    pygame.init()
    if WEB:
        # the page scales the canvas to the window; we match the window's shape
        screen = pygame.display.set_mode((browser_width(), HEIGHT))
    else:
        # desktop: resizable window, scaled with letterboxing (F11 = fullscreen)
        screen = pygame.display.set_mode((WIDTH, HEIGHT), pygame.SCALED | pygame.RESIZABLE)
    pygame.display.set_caption(TITLE)

    from engine import App
    app = App(screen)
    clock = pygame.time.Clock()
    refit_timer = 0.0

    while app.running:
        dt = min(clock.tick(FPS) / 1000.0, 0.05)
        for e in pygame.event.get():
            if e.type == pygame.QUIT:
                app.running = False
            else:
                app.handle(e)
        if WEB:
            refit_timer += dt
            if refit_timer > 0.75:
                refit_timer = 0.0
                old_size = app.screen.get_size()
                new_screen = refit_browser(app.screen)
                if new_screen.get_size() != old_size:
                    app.set_screen(new_screen)
        app.update(dt)
        app.draw()
        pygame.display.flip()
        await asyncio.sleep(0)  # REQUIRED for pygbag: hands control back to the browser

    pygame.quit()


asyncio.run(main())
