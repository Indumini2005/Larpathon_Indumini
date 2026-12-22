"""Tiny synthesizer: all sound effects are generated in code, so there are no audio files.
If audio is unavailable (some browsers, headless runs) everything silently does nothing."""
import array
import math
import random

import pygame


class Audio:
    def __init__(self):
        self.ok = False
        self.muted = False
        self.sounds = {}
        self.pending = []
        try:
            if not pygame.mixer.get_init():
                pygame.mixer.init(frequency=22050, size=-16, channels=1, buffer=512)
            init = pygame.mixer.get_init()
            if not init or abs(init[1]) != 16:
                return
            self.rate, _, self.channels = init
            self.pending = list(self._specs().items())
            self.ok = True
        except Exception:
            self.ok = False

    # ---------------------------------------------------------------- synthesis
    def _make(self, parts, vol=0.35):
        """parts: list of (freq_start, freq_end, seconds, wave, noise_amount)."""
        rate = self.rate
        buf = array.array("h")
        for f0, f1, dur, wave, noise in parts:
            n = int(rate * dur)
            phase = 0.0
            for i in range(n):
                k = i / max(1, n - 1)
                f = f0 + (f1 - f0) * k
                phase += 2 * math.pi * f / rate
                if wave == "square":
                    v = 1.0 if math.sin(phase) >= 0 else -1.0
                    v *= 0.5
                elif wave == "tri":
                    v = 2 / math.pi * math.asin(math.sin(phase))
                else:
                    v = math.sin(phase)
                if noise:
                    v = v * (1 - noise) + random.uniform(-1, 1) * noise
                env = min(1.0, i / (rate * 0.005)) * (1 - k) ** 1.6
                s = int(max(-1.0, min(1.0, v * env * vol)) * 32767)
                for _ in range(self.channels):
                    buf.append(s)
        return pygame.mixer.Sound(buffer=buf.tobytes())

    def _specs(self):
        m = lambda parts, vol=0.35: (parts, vol)  # noqa: E731  (built lazily in step())
        return {
            "click": m([(900, 900, 0.04, "tri", 0)], 0.25),
            "ding": m([(1046, 1046, 0.12, "sine", 0), (1318, 1318, 0.16, "sine", 0)], 0.22),
            "pour": m([(500, 300, 0.18, "sine", 0.5)], 0.25),
            "splash": m([(700, 200, 0.25, "sine", 0.7)], 0.35),
            "combo": m([(523, 523, 0.07, "tri", 0), (659, 659, 0.07, "tri", 0), (784, 784, 0.07, "tri", 0), (1046, 1046, 0.14, "tri", 0)], 0.3),
            # combo2..combo6: the same chime, a step higher for every reuse in a row
            **{"combo%d" % n: m([(f * k, f * k, 0.06, "tri", 0) for f in (523, 659, 784)] + [(1046 * k, 1046 * k, 0.13, "tri", 0)], 0.3)
               for n, k in ((2, 1.0), (3, 1.122), (4, 1.26), (5, 1.335), (6, 1.498))},
            "streak": m([(784, 784, 0.06, "tri", 0), (988, 988, 0.06, "tri", 0), (1175, 1175, 0.06, "tri", 0), (1568, 1568, 0.06, "tri", 0),
                         (1175, 1175, 0.06, "tri", 0), (1568, 1568, 0.06, "tri", 0), (2093, 2093, 0.26, "tri", 0)], 0.3),
            "hack": m([(880, 1320, 0.1, "sine", 0), (1320, 1320, 0.06, "sine", 0), (1760, 1760, 0.24, "sine", 0)], 0.3),
            "sms": m([(1568, 1568, 0.07, "sine", 0), (0, 0, 0.05, "sine", 0), (1568, 1568, 0.07, "sine", 0), (2093, 2093, 0.12, "sine", 0)], 0.25),
            "error": m([(220, 200, 0.09, "square", 0), (180, 160, 0.12, "square", 0)], 0.18),
            "miss": m([(200, 90, 0.4, "square", 0.1)], 0.22),
            "leak": m([(1400, 900, 0.06, "sine", 0), (1300, 800, 0.06, "sine", 0)], 0.25),
            "drip": m([(1500, 700, 0.07, "sine", 0)], 0.25),
            "clank": m([(320, 300, 0.06, "square", 0.4)], 0.2),
            "fix": m([(600, 1200, 0.16, "tri", 0), (1200, 1600, 0.1, "tri", 0)], 0.3),
            "valve": m([(260, 180, 0.12, "square", 0.3)], 0.18),
            "alert": m([(880, 880, 0.12, "square", 0), (660, 660, 0.12, "square", 0), (880, 880, 0.12, "square", 0)], 0.15),
            "star": m([(1046, 1046, 0.08, "sine", 0), (1568, 1568, 0.25, "sine", 0)], 0.3),
            "buy": m([(659, 659, 0.08, "tri", 0), (988, 988, 0.16, "tri", 0)], 0.3),
            "achieve": m([(784, 784, 0.08, "tri", 0), (988, 988, 0.08, "tri", 0), (1175, 1175, 0.08, "tri", 0), (1568, 1568, 0.22, "tri", 0)], 0.3),
            "win": m([(523, 523, 0.1, "tri", 0), (659, 659, 0.1, "tri", 0), (784, 784, 0.1, "tri", 0), (1046, 1046, 0.3, "tri", 0)], 0.32),
            "lose": m([(392, 392, 0.18, "tri", 0), (330, 330, 0.18, "tri", 0), (262, 262, 0.4, "tri", 0)], 0.3),
        }

    # ---------------------------------------------------------------- api
    def step(self):
        """Build one pending sound per frame so the browser never freezes at startup."""
        if not self.ok or not self.pending:
            return
        name, (parts, vol) = self.pending.pop(0)
        try:
            self.sounds[name] = self._make(parts, vol)
        except Exception:
            self.ok = False

    def play(self, name):
        if not self.ok or self.muted:
            return
        snd = self.sounds.get(name)
        if snd:
            try:
                snd.play()
            except Exception:
                pass
