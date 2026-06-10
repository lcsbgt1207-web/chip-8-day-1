"""
cpu.py — Cœur de l'interpréteur CHIP-8
Contient la classe Chip8CPU qui modélise :
  - la mémoire (4 KB)
  - les 16 registres V0–VF
  - le registre d'adressage I
  - le compteur de programme (PC)
  - la pile (stack) et le pointeur de pile (SP)
  - les timers DT (delay) et ST (sound)
  - l'écran 64×32 pixels
  - l'état du clavier (16 touches)
"""

import random

# --- Constantes de la machine CHIP-8 ---
MEMORY_SIZE   = 4096   # 4 KB de RAM
NUM_REGISTERS = 16     # V0 à VF
STACK_SIZE    = 16     # profondeur maximale de la pile d'appels
DISPLAY_W     = 64     # largeur de l'écran en pixels
DISPLAY_H     = 32     # hauteur de l'écran en pixels
PROGRAM_START = 0x200  # les programmes CHIP-8 commencent à l'adresse 0x200

# --- Police de caractères intégrée (sprites 4×5 pour les chiffres 0–F) ---
# Chaque chiffre hexadécimal est représenté par 5 octets.
# Chaque bit à 1 correspond à un pixel allumé.
FONT_SET = [
    0xF0, 0x90, 0x90, 0x90, 0xF0,  # 0
    0x20, 0x60, 0x20, 0x20, 0x70,  # 1
    0xF0, 0x10, 0xF0, 0x80, 0xF0,  # 2
    0xF0, 0x10, 0xF0, 0x10, 0xF0,  # 3
    0x90, 0x90, 0xF0, 0x10, 0x10,  # 4
    0xF0, 0x80, 0xF0, 0x10, 0xF0,  # 5
    0xF0, 0x80, 0xF0, 0x90, 0xF0,  # 6
    0xF0, 0x10, 0x20, 0x40, 0x40,  # 7
    0xF0, 0x90, 0xF0, 0x90, 0xF0,  # 8
    0xF0, 0x90, 0xF0, 0x10, 0xF0,  # 9
    0xF0, 0x90, 0xF0, 0x90, 0x90,  # A
    0xE0, 0x90, 0xE0, 0x90, 0xE0,  # B
    0xF0, 0x80, 0x80, 0x80, 0xF0,  # C
    0xE0, 0x90, 0x90, 0x90, 0xE0,  # D
    0xF0, 0x80, 0xF0, 0x80, 0xF0,  # E
    0xF0, 0x80, 0xF0, 0x80, 0x80,  # F
]


class Chip8CPU:
    """
    Modélise l'ensemble du matériel CHIP-8 et implémente
    le décodage + l'exécution de chaque opcode.
    """

    def __init__(self):
        # ── Mémoire : tableau de 4096 octets initialisés à 0 ──
        self.memory = [0] * MEMORY_SIZE

        # ── Registres généraux V0 à VF (index 0 à 15) ──
        self.V = [0] * NUM_REGISTERS

        # ── Registre d'adressage I (pointe vers une adresse mémoire) ──
        self.I = 0

        # ── Compteur de programme : commence à 0x200 ──
        self.PC = PROGRAM_START

        # ── Pile (stack) pour les retours de sous-routines ──
        self.stack = [0] * STACK_SIZE
        self.SP = -1  # pointeur de pile, -1 = pile vide

        # ── Timers (décomptent de 60 fois par seconde jusqu'à 0) ──
        self.delay_timer = 0  # DT : timer de délai général
        self.sound_timer = 0  # ST : émet un bip quand > 0

        # ── Écran : matrice 64×32 de booléens (True = pixel allumé) ──
        self.display = [[False] * DISPLAY_W for _ in range(DISPLAY_H)]
        self.draw_flag = False  # True quand l'écran doit être rafraîchi

        # ── Clavier : 16 touches (0x0 à 0xF), True = enfoncée ──
        self.keys = [False] * 16

        # ── Chargement de la police en mémoire (adresses 0x000 à 0x04F) ──
        for i, byte in enumerate(FONT_SET):
            self.memory[i] = byte

    # ────────────────────────────────────────────────────────────────
    # Chargement d'une ROM
    # ────────────────────────────────────────────────────────────────

    def load_rom(self, path: str):
        """
        Lit un fichier ROM binaire et copie ses octets en mémoire
        à partir de l'adresse 0x200.
        """
        with open(path, "rb") as f:
            data = f.read()
        if len(data) > MEMORY_SIZE - PROGRAM_START:
            raise ValueError(f"ROM trop grande : {len(data)} octets (max {MEMORY_SIZE - PROGRAM_START})")
        for i, byte in enumerate(data):
            self.memory[PROGRAM_START + i] = byte
        print(f"[CHIP-8] ROM chargée : {path} ({len(data)} octets)")

    # ────────────────────────────────────────────────────────────────
    # Cycle CPU : fetch → decode → execute
    # ────────────────────────────────────────────────────────────────

    def cycle(self):
        """
        Exécute un cycle complet :
        1. Fetch   : lit 2 octets consécutifs en mémoire → opcode 16 bits
        2. Decode  : extrait les nibbles (groupes de 4 bits) utiles
        3. Execute : appelle la bonne méthode selon l'opcode
        """
        # 1. FETCH — lecture de l'opcode (big-endian : octet fort en premier)
        high = self.memory[self.PC]
        low  = self.memory[self.PC + 1]
        opcode = (high << 8) | low  # assemble les 2 octets en un entier 16 bits
        self.PC += 2                # avance le PC vers la prochaine instruction

        # 2. DECODE — extraction des champs standards d'un opcode CHIP-8
        #   Format général : 0xABCD
        #   nib1 = A  (type d'instruction)
        #   x    = B  (index du registre Vx)
        #   y    = C  (index du registre Vy)
        #   n    = D  (nibble, 4 bits)
        #   kk   = CD (octet immédiat)
        #   nnn  = BCD (adresse sur 12 bits)
        nib1 = (opcode & 0xF000) >> 12
        x    = (opcode & 0x0F00) >> 8
        y    = (opcode & 0x00F0) >> 4
        n    =  opcode & 0x000F
        kk   =  opcode & 0x00FF
        nnn  =  opcode & 0x0FFF

        # 3. EXECUTE — dispatch vers la bonne instruction
        self._execute(opcode, nib1, x, y, n, kk, nnn)

    def _execute(self, opcode, nib1, x, y, n, kk, nnn):
        """
        Dispatche l'opcode vers la méthode d'implémentation correspondante.
        Suit exactement la spécification officielle CHIP-8.
        """

        # ── 0x00E0 : CLS — efface l'écran ──
        if opcode == 0x00E0:
            self.display = [[False] * DISPLAY_W for _ in range(DISPLAY_H)]
            self.draw_flag = True

        # ── 0x00EE : RET — retour de sous-routine ──
        elif opcode == 0x00EE:
            self.PC = self.stack[self.SP]
            self.SP -= 1

        # ── 0x1NNN : JP addr — saut inconditionnel ──
        elif nib1 == 0x1:
            self.PC = nnn

        # ── 0x2NNN : CALL addr — appel de sous-routine ──
        elif nib1 == 0x2:
            self.SP += 1
            self.stack[self.SP] = self.PC  # sauvegarde l'adresse de retour
            self.PC = nnn

        # ── 0x3XKK : SE Vx, byte — skip si Vx == kk ──
        elif nib1 == 0x3:
            if self.V[x] == kk:
                self.PC += 2

        # ── 0x4XKK : SNE Vx, byte — skip si Vx != kk ──
        elif nib1 == 0x4:
            if self.V[x] != kk:
                self.PC += 2

        # ── 0x5XY0 : SE Vx, Vy — skip si Vx == Vy ──
        elif nib1 == 0x5 and n == 0:
            if self.V[x] == self.V[y]:
                self.PC += 2

        # ── 0x6XKK : LD Vx, byte — charge kk dans Vx ──
        elif nib1 == 0x6:
            self.V[x] = kk

        # ── 0x7XKK : ADD Vx, byte — ajoute kk à Vx (sans carry) ──
        elif nib1 == 0x7:
            self.V[x] = (self.V[x] + kk) & 0xFF  # masque sur 8 bits

        # ── Groupe 0x8 : opérations arithmétiques et logiques ──
        elif nib1 == 0x8:
            self._op_8(x, y, n)

        # ── 0x9XY0 : SNE Vx, Vy — skip si Vx != Vy ──
        elif nib1 == 0x9 and n == 0:
            if self.V[x] != self.V[y]:
                self.PC += 2

        # ── 0xANNN : LD I, addr — charge nnn dans I ──
        elif nib1 == 0xA:
            self.I = nnn

        # ── 0xBNNN : JP V0, addr — saut à nnn + V0 ──
        elif nib1 == 0xB:
            self.PC = nnn + self.V[0]

        # ── 0xCXKK : RND Vx, byte — Vx = random AND kk ──
        elif nib1 == 0xC:
            self.V[x] = random.randint(0, 255) & kk

        # ── 0xDXYN : DRW Vx, Vy, nibble — dessine un sprite ──
        elif nib1 == 0xD:
            self._op_draw(x, y, n)

        # ── Groupe 0xE : instructions liées au clavier ──
        elif nib1 == 0xE:
            self._op_E(x, kk)

        # ── Groupe 0xF : instructions diverses ──
        elif nib1 == 0xF:
            self._op_F(x, kk)

        else:
            print(f"[CHIP-8] Opcode inconnu : {opcode:#06x} à PC={self.PC - 2:#06x}")

    # ────────────────────────────────────────────────────────────────
    # Groupe 0x8 : ALU (Arithmetic Logic Unit)
    # ────────────────────────────────────────────────────────────────

    def _op_8(self, x, y, n):
        """
        Toutes les opérations arithmétiques et logiques entre registres.
        VF est souvent utilisé comme flag de carry/borrow/overflow.
        """
        if n == 0x0:
            # LD Vx, Vy — copie Vy dans Vx
            self.V[x] = self.V[y]

        elif n == 0x1:
            # OR Vx, Vy — OU bit à bit
            self.V[x] |= self.V[y]

        elif n == 0x2:
            # AND Vx, Vy — ET bit à bit
            self.V[x] &= self.V[y]

        elif n == 0x3:
            # XOR Vx, Vy — OU exclusif bit à bit
            self.V[x] ^= self.V[y]

        elif n == 0x4:
            # ADD Vx, Vy — addition avec carry
            result = self.V[x] + self.V[y]
            self.V[0xF] = 1 if result > 0xFF else 0  # carry flag
            self.V[x] = result & 0xFF

        elif n == 0x5:
            # SUB Vx, Vy — soustraction, VF = NOT borrow
            self.V[0xF] = 1 if self.V[x] >= self.V[y] else 0
            self.V[x] = (self.V[x] - self.V[y]) & 0xFF

        elif n == 0x6:
            # SHR Vx — décalage à droite de 1 bit, VF = bit perdu
            self.V[0xF] = self.V[x] & 0x1  # bit le moins significatif
            self.V[x] >>= 1

        elif n == 0x7:
            # SUBN Vx, Vy — Vx = Vy - Vx, VF = NOT borrow
            self.V[0xF] = 1 if self.V[y] >= self.V[x] else 0
            self.V[x] = (self.V[y] - self.V[x]) & 0xFF

        elif n == 0xE:
            # SHL Vx — décalage à gauche de 1 bit, VF = bit perdu
            self.V[0xF] = (self.V[x] >> 7) & 0x1  # bit le plus significatif
            self.V[x] = (self.V[x] << 1) & 0xFF

    # ────────────────────────────────────────────────────────────────
    # 0xDXYN : dessin de sprite
    # ────────────────────────────────────────────────────────────────

    def _op_draw(self, x, y, n):
        """
        Dessine un sprite de n octets à la position (Vx, Vy).
        - Le sprite est lu depuis la mémoire à l'adresse I.
        - Chaque bit à 1 XOR le pixel correspondant à l'écran.
        - VF = 1 si une collision (pixel éteint par le XOR) est détectée.

        Le XOR est la clé : si un pixel est déjà allumé et qu'on dessine
        par-dessus, il s'éteint → c'est une collision.
        """
        vx = self.V[x] % DISPLAY_W  # position X, bouclée sur l'écran
        vy = self.V[y] % DISPLAY_H  # position Y, bouclée sur l'écran
        self.V[0xF] = 0  # reset du flag de collision

        for row in range(n):
            sprite_byte = self.memory[self.I + row]  # 1 octet = 8 pixels en largeur
            for col in range(8):
                # Extrait le bit col depuis la gauche (bit 7 = gauche, bit 0 = droite)
                pixel_on = (sprite_byte >> (7 - col)) & 0x1
                if pixel_on:
                    px = (vx + col) % DISPLAY_W
                    py = (vy + row) % DISPLAY_H
                    if self.display[py][px]:  # collision si pixel déjà allumé
                        self.V[0xF] = 1
                    self.display[py][px] ^= True  # XOR : bascule l'état du pixel

        self.draw_flag = True

    # ────────────────────────────────────────────────────────────────
    # Groupe 0xE : clavier
    # ────────────────────────────────────────────────────────────────

    def _op_E(self, x, kk):
        if kk == 0x9E:
            # SKP Vx — skip si la touche Vx est enfoncée
            if self.keys[self.V[x]]:
                self.PC += 2
        elif kk == 0xA1:
            # SKNP Vx — skip si la touche Vx N'est PAS enfoncée
            if not self.keys[self.V[x]]:
                self.PC += 2

    # ────────────────────────────────────────────────────────────────
    # Groupe 0xF : instructions diverses
    # ────────────────────────────────────────────────────────────────

    def _op_F(self, x, kk):
        if kk == 0x07:
            # LD Vx, DT — lit le timer de délai dans Vx
            self.V[x] = self.delay_timer

        elif kk == 0x0A:
            # LD Vx, K — BLOQUANT : attend qu'une touche soit pressée
            # On recule le PC pour rejouer cette instruction au prochain cycle
            # jusqu'à ce qu'une touche soit détectée
            for i, pressed in enumerate(self.keys):
                if pressed:
                    self.V[x] = i
                    return
            self.PC -= 2  # revient en arrière : busy-wait

        elif kk == 0x15:
            # LD DT, Vx — charge Vx dans le timer de délai
            self.delay_timer = self.V[x]

        elif kk == 0x18:
            # LD ST, Vx — charge Vx dans le timer sonore
            self.sound_timer = self.V[x]

        elif kk == 0x1E:
            # ADD I, Vx — I = I + Vx
            self.I = (self.I + self.V[x]) & 0xFFFF

        elif kk == 0x29:
            # LD F, Vx — I pointe vers le sprite du chiffre Vx
            # Chaque sprite fait 5 octets, commence à l'adresse 0
            self.I = self.V[x] * 5

        elif kk == 0x33:
            # LD B, Vx — stocke la représentation BCD de Vx en I, I+1, I+2
            # BCD = Binary Coded Decimal : sépare les centaines, dizaines, unités
            val = self.V[x]
            self.memory[self.I]     = val // 100
            self.memory[self.I + 1] = (val % 100) // 10
            self.memory[self.I + 2] = val % 10

        elif kk == 0x55:
            # LD [I], Vx — sauvegarde V0 à Vx en mémoire à partir de I
            for i in range(x + 1):
                self.memory[self.I + i] = self.V[i]

        elif kk == 0x65:
            # LD Vx, [I] — charge V0 à Vx depuis la mémoire à partir de I
            for i in range(x + 1):
                self.V[i] = self.memory[self.I + i]

    # ────────────────────────────────────────────────────────────────
    # Mise à jour des timers (à appeler 60 fois par seconde)
    # ────────────────────────────────────────────────────────────────

    def update_timers(self):
        """
        Décrémente DT et ST de 1 si > 0.
        À appeler à une fréquence de 60 Hz séparément de la fréquence CPU.
        """
        if self.delay_timer > 0:
            self.delay_timer -= 1
        if self.sound_timer > 0:
            self.sound_timer -= 1
