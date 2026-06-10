"""
main.py — Point d'entrée de l'émulateur CHIP-8
Usage :
    python main.py <chemin_vers_la_ROM>
Exemple :
    python main.py roms/pong.ch8
"""

import sys
from emulator import Emulator


def main():
    if len(sys.argv) != 2:
        print("Usage : python main.py <chemin_vers_la_ROM>")
        print("Exemple : python main.py roms/pong.ch8")
        sys.exit(1)

    rom_path = sys.argv[1]

    try:
        emu = Emulator(rom_path)
        emu.run()
    except FileNotFoundError:
        print(f"Erreur : fichier ROM introuvable → {rom_path}")
        sys.exit(1)
    except ValueError as e:
        print(f"Erreur ROM : {e}")
        sys.exit(1)
    except Exception as e:
        print(f"Erreur inattendue : {e}")
        raise


if __name__ == "__main__":
    main()
