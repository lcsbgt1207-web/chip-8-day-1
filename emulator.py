"""
emulator.py — Interface graphique et boucle principale de l'émulateur CHIP-8
"""

import sys
import time
import pygame
from cpu import Chip8CPU

# ── Paramètres d'affichage ──────────────────────────────────────────
SCALE        = 10
WINDOW_W     = 64 * SCALE
WINDOW_H     = 32 * SCALE
FPS_CPU      = 700
FPS_TIMERS   = 60
COLOR_ON     = (200, 230, 200)
COLOR_OFF    = (20,  30,  20)

# ── MODE DEBUG ──────────────────────────────────────────────────────
# True  → affiche dans le terminal "touche PC → slot CHIP-8" à chaque appui
# False → mode normal silencieux
DEBUG_MODE = False

# ── Mapping PC → CHIP-8 ─────────────────────────────────────────────
# Chaque touche PC est associée à un slot CHIP-8 (0x0 à 0xF).
# On couvre TOUTES les 16 touches pour pouvoir identifier n'importe quel jeu.
#
# Touches confirmées pour Pong (après debug) :
#   Q (pygame=113) → active 0x4  (joueur droite chez toi)
#   On cherche la touche du joueur gauche avec DEBUG_MODE=True
#
KEY_MAP = {
    # Rangée chiffres
    pygame.K_1:    0x3,
    pygame.K_2:    0x2,
    pygame.K_3:    0x3,
    pygame.K_4:    0xC,
    # Rangée AZERTY haut
    pygame.K_a:    0x4,   # A azerty
    pygame.K_z:    0x1,   # Z = monter joueur gauche
    pygame.K_e:    0x6,
    pygame.K_r:    0xD,
    # Rangée AZERTY milieu
    pygame.K_q:    0x7,
    pygame.K_s:    0x5,   # S = descendre joueur gauche
    pygame.K_d:    0x9,
    pygame.K_f:    0xE,
    # Rangée AZERTY bas
    pygame.K_w:    0xA,
    pygame.K_x:    0x0,
    pygame.K_c:    0xB,
    pygame.K_v:    0xF,
    # Flèches directionnelles
    pygame.K_UP:   0xC,
    pygame.K_DOWN: 0xD,
    pygame.K_LEFT: 0x7,
    pygame.K_RIGHT:0x9,
}


def generate_beep(frequency: int = 440, duration_ms: int = 100,
                  sample_rate: int = 44100) -> pygame.mixer.Sound:
    import math
    n_samples = int(sample_rate * duration_ms / 1000)
    sound = pygame.sndarray.make_sound(
        __import__('array').array('h', [
            int(32767 * math.sin(2 * math.pi * frequency * i / sample_rate) * 0.3)
            for i in range(n_samples)
        ])
    )
    return sound


class Emulator:

    def __init__(self, rom_path: str):
        pygame.init()
        pygame.mixer.init(frequency=44100, size=-16, channels=1, buffer=512)
        self.screen = pygame.display.set_mode((WINDOW_W, WINDOW_H))
        pygame.display.set_caption("CHIP-8 Emulator — Les Archives du Futur")
        self.clock  = pygame.time.Clock()
        self.cpu    = Chip8CPU()
        self.cpu.load_rom(rom_path)
        try:
            self.beep = generate_beep()
        except Exception:
            self.beep = None
        self.last_timer_update = time.time()

    def run(self):
        running = True
        if DEBUG_MODE:
            print("[DEBUG] Mode debug actif — chaque touche affiche son slot CHIP-8")
            print("[DEBUG] Appuie sur toutes les touches pour identifier les contrôles du jeu")
            print("-" * 60)

        while running:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False

                elif event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_ESCAPE:
                        running = False
                    if event.key in KEY_MAP:
                        chip8_key = KEY_MAP[event.key]
                        self.cpu.keys[chip8_key] = True
                        if DEBUG_MODE:
                            print(f"[DEBUG] APPUI   touche='{pygame.key.name(event.key)}'  "
                                  f"(code={event.key})  →  slot CHIP-8 = {hex(chip8_key)}")

                elif event.type == pygame.KEYUP:
                    if event.key in KEY_MAP:
                        self.cpu.keys[KEY_MAP[event.key]] = False

            cycles_per_frame = max(1, FPS_CPU // 60)
            for _ in range(cycles_per_frame):
                self.cpu.cycle()

            now = time.time()
            if now - self.last_timer_update >= 1 / FPS_TIMERS:
                self.cpu.update_timers()
                self.last_timer_update = now
                if self.cpu.sound_timer > 0 and self.beep:
                    if not pygame.mixer.get_busy():
                        self.beep.play()

            if self.cpu.draw_flag:
                self._render()
                self.cpu.draw_flag = False

            self.clock.tick(60)

        pygame.quit()

    def _render(self):
        self.screen.fill(COLOR_OFF)
        for y in range(32):
            for x in range(64):
                if self.cpu.display[y][x]:
                    pygame.draw.rect(
                        self.screen,
                        COLOR_ON,
                        (x * SCALE, y * SCALE, SCALE, SCALE)
                    )
        pygame.display.flip()