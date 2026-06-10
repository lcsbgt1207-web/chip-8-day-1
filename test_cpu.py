"""
test_cpu.py — Tests unitaires de l'interpréteur CHIP-8
Teste chaque catégorie d'opcode indépendamment, sans pygame.
Lancement : python -m pytest test_cpu.py -v
         ou : python test_cpu.py
"""

import sys
import os
sys.path.insert(0, os.path.dirname(__file__))

from cpu import Chip8CPU, PROGRAM_START


def make_cpu(*opcodes):
    """
    Crée un CPU propre et charge une séquence d'opcodes en mémoire.
    Chaque opcode est un entier 16 bits.
    """
    cpu = Chip8CPU()
    for i, op in enumerate(opcodes):
        cpu.memory[PROGRAM_START + i * 2]     = (op >> 8) & 0xFF
        cpu.memory[PROGRAM_START + i * 2 + 1] = op & 0xFF
    return cpu


# ═══════════════════════════════════════════════════════════════════
# Tests des opcodes de base
# ═══════════════════════════════════════════════════════════════════

def test_00E0_clear_screen():
    """CLS — l'écran doit être entièrement éteint après 0x00E0"""
    cpu = make_cpu(0x00E0)
    cpu.display[0][0] = True
    cpu.display[10][30] = True
    cpu.cycle()
    assert not any(cpu.display[y][x] for y in range(32) for x in range(64))
    assert cpu.draw_flag


def test_00EE_return():
    """RET — doit restaurer le PC et décrémenter SP"""
    cpu = make_cpu(0x00EE)
    cpu.SP = 0
    cpu.stack[0] = 0x400
    cpu.cycle()
    assert cpu.PC == 0x400
    assert cpu.SP == -1


def test_1NNN_jump():
    """JP 0x300 — doit positionner PC à 0x300"""
    cpu = make_cpu(0x1300)
    cpu.cycle()
    assert cpu.PC == 0x300


def test_2NNN_call():
    """CALL 0x300 — doit empiler le PC courant et sauter à 0x300"""
    cpu = make_cpu(0x2300)
    cpu.cycle()
    assert cpu.PC == 0x300
    assert cpu.SP == 0
    assert cpu.stack[0] == PROGRAM_START + 2


def test_3XKK_skip_equal():
    """SE V0, 0x42 — doit sauter si V0 == 0x42"""
    cpu = make_cpu(0x3042)
    cpu.V[0] = 0x42
    pc_before = cpu.PC
    cpu.cycle()
    assert cpu.PC == pc_before + 4  # +2 (normal) +2 (skip)


def test_3XKK_no_skip():
    """SE V0, 0x42 — ne doit PAS sauter si V0 != 0x42"""
    cpu = make_cpu(0x3042)
    cpu.V[0] = 0x00
    pc_before = cpu.PC
    cpu.cycle()
    assert cpu.PC == pc_before + 2


def test_4XKK_skip_not_equal():
    """SNE V0, 0x42 — doit sauter si V0 != 0x42"""
    cpu = make_cpu(0x4042)
    cpu.V[0] = 0x00
    pc_before = cpu.PC
    cpu.cycle()
    assert cpu.PC == pc_before + 4


def test_6XKK_load():
    """LD V3, 0xAB — doit charger 0xAB dans V3"""
    cpu = make_cpu(0x63AB)
    cpu.cycle()
    assert cpu.V[3] == 0xAB


def test_7XKK_add_no_carry():
    """ADD V2, 0x10 — addition sans carry, résultat tronqué à 8 bits"""
    cpu = make_cpu(0x7210)
    cpu.V[2] = 0x05
    cpu.cycle()
    assert cpu.V[2] == 0x15


def test_7XKK_overflow():
    """ADD V2, 0x01 avec V2=0xFF — doit boucler à 0x00 (pas de carry stocké)"""
    cpu = make_cpu(0x7201)
    cpu.V[2] = 0xFF
    cpu.cycle()
    assert cpu.V[2] == 0x00


def test_ANNN_load_I():
    """LD I, 0x500 — doit charger 0x500 dans I"""
    cpu = make_cpu(0xA500)
    cpu.cycle()
    assert cpu.I == 0x500


# ═══════════════════════════════════════════════════════════════════
# Tests du groupe 0x8 (ALU)
# ═══════════════════════════════════════════════════════════════════

def test_8XY0_assign():
    """LD V0, V1 — copie V1 dans V0"""
    cpu = make_cpu(0x8010)
    cpu.V[1] = 0x55
    cpu.cycle()
    assert cpu.V[0] == 0x55


def test_8XY1_or():
    """OR V0, V1"""
    cpu = make_cpu(0x8011)
    cpu.V[0] = 0b1010
    cpu.V[1] = 0b0101
    cpu.cycle()
    assert cpu.V[0] == 0b1111


def test_8XY2_and():
    """AND V0, V1"""
    cpu = make_cpu(0x8012)
    cpu.V[0] = 0b1110
    cpu.V[1] = 0b1010
    cpu.cycle()
    assert cpu.V[0] == 0b1010


def test_8XY3_xor():
    """XOR V0, V1"""
    cpu = make_cpu(0x8013)
    cpu.V[0] = 0b1100
    cpu.V[1] = 0b1010
    cpu.cycle()
    assert cpu.V[0] == 0b0110


def test_8XY4_add_with_carry():
    """ADD V0, V1 avec débordement → VF = 1"""
    cpu = make_cpu(0x8014)
    cpu.V[0] = 0xFF
    cpu.V[1] = 0x02
    cpu.cycle()
    assert cpu.V[0] == 0x01   # (0xFF + 0x02) & 0xFF
    assert cpu.V[0xF] == 1


def test_8XY4_add_no_carry():
    """ADD V0, V1 sans débordement → VF = 0"""
    cpu = make_cpu(0x8014)
    cpu.V[0] = 0x01
    cpu.V[1] = 0x01
    cpu.cycle()
    assert cpu.V[0] == 0x02
    assert cpu.V[0xF] == 0


def test_8XY5_sub_no_borrow():
    """SUB V0, V1 sans borrow → VF = 1"""
    cpu = make_cpu(0x8015)
    cpu.V[0] = 0x0A
    cpu.V[1] = 0x05
    cpu.cycle()
    assert cpu.V[0] == 0x05
    assert cpu.V[0xF] == 1


def test_8XY5_sub_with_borrow():
    """SUB V0, V1 avec borrow → VF = 0"""
    cpu = make_cpu(0x8015)
    cpu.V[0] = 0x05
    cpu.V[1] = 0x0A
    cpu.cycle()
    assert cpu.V[0] == 0xFB  # (0x05 - 0x0A) & 0xFF
    assert cpu.V[0xF] == 0


def test_8XY6_shift_right():
    """SHR V0 — décalage à droite, VF = bit perdu"""
    cpu = make_cpu(0x8006)
    cpu.V[0] = 0b0101
    cpu.cycle()
    assert cpu.V[0] == 0b0010
    assert cpu.V[0xF] == 1


def test_8XYE_shift_left():
    """SHL V0 — décalage à gauche, VF = bit perdu"""
    cpu = make_cpu(0x800E)
    cpu.V[0] = 0b10000001
    cpu.cycle()
    assert cpu.V[0] == 0b00000010
    assert cpu.V[0xF] == 1


# ═══════════════════════════════════════════════════════════════════
# Tests du dessin de sprite (0xDXYN)
# ═══════════════════════════════════════════════════════════════════

def test_DXYN_draw_no_collision():
    """Dessine un sprite simple, pas de collision → VF = 0"""
    cpu = make_cpu(0xD001)  # DRW V0, V0, 1 → dessine 1 octet à (0, 0)
    cpu.V[0] = 0
    cpu.I = 0x300
    cpu.memory[0x300] = 0b10000000  # seul pixel à (0,0)
    cpu.cycle()
    assert cpu.display[0][0] == True
    assert cpu.V[0xF] == 0


def test_DXYN_collision():
    """Dessine sur un pixel déjà allumé → VF = 1 et le pixel s'éteint"""
    cpu = make_cpu(0xD001)
    cpu.V[0] = 0
    cpu.I = 0x300
    cpu.memory[0x300] = 0b10000000
    cpu.display[0][0] = True  # pixel déjà allumé
    cpu.cycle()
    assert cpu.display[0][0] == False  # XOR : allumé XOR allumé = éteint
    assert cpu.V[0xF] == 1


# ═══════════════════════════════════════════════════════════════════
# Tests des instructions 0xF
# ═══════════════════════════════════════════════════════════════════

def test_FX33_bcd():
    """BCD de 156 → centaines=1, dizaines=5, unités=6"""
    cpu = make_cpu(0xF033)
    cpu.V[0] = 156
    cpu.I = 0x300
    cpu.cycle()
    assert cpu.memory[0x300] == 1
    assert cpu.memory[0x301] == 5
    assert cpu.memory[0x302] == 6


def test_FX55_store_registers():
    """Sauvegarde V0–V2 en mémoire"""
    cpu = make_cpu(0xF255)  # LD [I], V2 → sauvegarde V0, V1, V2
    cpu.V[0] = 0x10
    cpu.V[1] = 0x20
    cpu.V[2] = 0x30
    cpu.I = 0x300
    cpu.cycle()
    assert cpu.memory[0x300] == 0x10
    assert cpu.memory[0x301] == 0x20
    assert cpu.memory[0x302] == 0x30


def test_FX65_load_registers():
    """Charge depuis la mémoire dans V0–V2"""
    cpu = make_cpu(0xF265)  # LD V2, [I]
    cpu.I = 0x300
    cpu.memory[0x300] = 0xAA
    cpu.memory[0x301] = 0xBB
    cpu.memory[0x302] = 0xCC
    cpu.cycle()
    assert cpu.V[0] == 0xAA
    assert cpu.V[1] == 0xBB
    assert cpu.V[2] == 0xCC


def test_FX07_get_delay():
    """LD V0, DT — lit la valeur du delay timer"""
    cpu = make_cpu(0xF007)
    cpu.delay_timer = 42
    cpu.cycle()
    assert cpu.V[0] == 42


def test_FX15_set_delay():
    """LD DT, V0 — charge V0 dans le delay timer"""
    cpu = make_cpu(0xF015)
    cpu.V[0] = 99
    cpu.cycle()
    assert cpu.delay_timer == 99


def test_update_timers():
    """Les timers décomptent correctement jusqu'à 0"""
    cpu = Chip8CPU()
    cpu.delay_timer = 3
    cpu.sound_timer = 1
    cpu.update_timers()
    assert cpu.delay_timer == 2
    assert cpu.sound_timer == 0
    cpu.update_timers()
    assert cpu.delay_timer == 1
    assert cpu.sound_timer == 0  # reste à 0, ne passe pas en négatif
    cpu.update_timers()
    assert cpu.delay_timer == 0


# ═══════════════════════════════════════════════════════════════════
# Lancement direct (sans pytest)
# ═══════════════════════════════════════════════════════════════════

if __name__ == "__main__":
    tests = [v for k, v in globals().items() if k.startswith("test_")]
    passed = 0
    failed = 0
    for test_fn in tests:
        try:
            test_fn()
            print(f"  ✓  {test_fn.__name__}")
            passed += 1
        except AssertionError as e:
            print(f"  ✗  {test_fn.__name__}  →  {e}")
            failed += 1
        except Exception as e:
            print(f"  ✗  {test_fn.__name__}  →  Exception : {e}")
            failed += 1
    print(f"\n{'='*50}")
    print(f"  {passed} tests réussis, {failed} échoués")
    sys.exit(0 if failed == 0 else 1)
