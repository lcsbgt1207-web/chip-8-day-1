# Interpréteur CHIP-8 — Les Archives du Futur

Émulateur CHIP-8 développé en Python dans le cadre du projet Bachelor B2  
**Les Archives du Futur** — Conservation du patrimoine culturel technologique.

---

## Prérequis

- Python 3.8 ou supérieur
- pygame

### Installation des dépendances

```bash
pip install pygame
```

---

## Lancement

```bash
python main.py <chemin_vers_la_ROM>
```

**Exemple :**
```bash
python main.py roms/pong.ch8
```

> Des ROMs libres de droits sont disponibles sur :  
> https://github.com/kripod/chip8-roms

---

## Contrôles

| Clavier CHIP-8 | Clavier PC |
|:--------------:|:----------:|
| `1` `2` `3` `C` | `1` `2` `3` `4` |
| `4` `5` `6` `D` | `A` `Z` `E` `R` |
| `7` `8` `9` `E` | `Q` `S` `D` `F` |
| `A` `0` `B` `F` | `W` `X` `C` `V` |

Appuie sur **Échap** pour quitter.

---

## Structure du projet

```
chip8/
├── main.py        # Point d'entrée — parse les arguments et lance l'émulateur
├── cpu.py         # Cœur du CHIP-8 : mémoire, registres, décodage, opcodes
├── emulator.py    # Interface pygame : fenêtre, clavier, son, boucle principale
├── test_cpu.py    # Tests unitaires de chaque opcode
└── README.md      # Ce fichier
```

---

## Architecture technique

### cpu.py — La machine virtuelle

La classe `Chip8CPU` modélise l'ensemble du matériel CHIP-8 :

| Composant | Implémentation Python |
|---|---|
| Mémoire 4 KB | `list` de 4096 entiers (`self.memory`) |
| Registres V0–VF | `list` de 16 entiers (`self.V`) |
| Registre I | `int` (`self.I`) |
| Program Counter | `int` (`self.PC`, commence à `0x200`) |
| Stack (16 niveaux) | `list` + pointeur `self.SP` |
| Timers DT / ST | `int` décrémenter à 60 Hz |
| Écran 64×32 | `list` 2D de `bool` |
| Clavier 16 touches | `list` de 16 `bool` |

**Cycle CPU (fetch → decode → execute) :**

```
1. Fetch   : lit 2 octets à PC → opcode 16 bits
2. Decode  : extrait nib1, x, y, n, kk, nnn depuis l'opcode
3. Execute : dispatch vers la méthode correspondante
```

### emulator.py — L'interface

- **Affichage** : chaque pixel CHIP-8 = carré de 10×10 px (configurable via `SCALE`)
- **Clavier** : mapping CHIP-8 → AZERTY/QWERTY via `KEY_MAP`
- **Son** : bip sinusoïdal généré en mémoire (sans fichier audio)
- **Cadence** : ~700 instructions/s pour le CPU, 60 Hz pour les timers

---

## Lancer les tests

```bash
python test_cpu.py
```

Ou avec pytest :
```bash
pip install pytest
python -m pytest test_cpu.py -v
```

---

## Opcodes implémentés

| Opcode | Mnémonique | Description |
|--------|-----------|-------------|
| `00E0` | CLS | Efface l'écran |
| `00EE` | RET | Retour de sous-routine |
| `1NNN` | JP addr | Saut à l'adresse NNN |
| `2NNN` | CALL addr | Appel de sous-routine |
| `3XKK` | SE Vx, byte | Skip si Vx == KK |
| `4XKK` | SNE Vx, byte | Skip si Vx != KK |
| `5XY0` | SE Vx, Vy | Skip si Vx == Vy |
| `6XKK` | LD Vx, byte | Charge KK dans Vx |
| `7XKK` | ADD Vx, byte | Vx += KK (sans carry) |
| `8XY0` | LD Vx, Vy | Copie Vy dans Vx |
| `8XY1` | OR Vx, Vy | Vx |= Vy |
| `8XY2` | AND Vx, Vy | Vx &= Vy |
| `8XY3` | XOR Vx, Vy | Vx ^= Vy |
| `8XY4` | ADD Vx, Vy | Vx += Vy, VF = carry |
| `8XY5` | SUB Vx, Vy | Vx -= Vy, VF = NOT borrow |
| `8XY6` | SHR Vx | Vx >>= 1, VF = bit perdu |
| `8XY7` | SUBN Vx, Vy | Vx = Vy - Vx, VF = NOT borrow |
| `8XYE` | SHL Vx | Vx <<= 1, VF = bit perdu |
| `9XY0` | SNE Vx, Vy | Skip si Vx != Vy |
| `ANNN` | LD I, addr | I = NNN |
| `BNNN` | JP V0, addr | PC = NNN + V0 |
| `CXKK` | RND Vx, byte | Vx = random() AND KK |
| `DXYN` | DRW Vx, Vy, n | Dessine sprite, VF = collision |
| `EX9E` | SKP Vx | Skip si touche Vx enfoncée |
| `EXA1` | SKNP Vx | Skip si touche Vx relâchée |
| `FX07` | LD Vx, DT | Vx = delay_timer |
| `FX0A` | LD Vx, K | Attend une touche → Vx |
| `FX15` | LD DT, Vx | delay_timer = Vx |
| `FX18` | LD ST, Vx | sound_timer = Vx |
| `FX1E` | ADD I, Vx | I += Vx |
| `FX29` | LD F, Vx | I = adresse du sprite du chiffre Vx |
| `FX33` | LD B, Vx | Stocke BCD de Vx en I, I+1, I+2 |
| `FX55` | LD [I], Vx | Sauvegarde V0–Vx en mémoire |
| `FX65` | LD Vx, [I] | Charge V0–Vx depuis la mémoire |

---

## Auteurs

Projet réalisé par l'équipe (5 membres) — Bachelor Informatique B2  
Module : TH6_DSNS 1A + 1B — Projet TP
