"""Entry point Curve Strike — Free-Kick Physics 2D."""

from __future__ import annotations

import sys

import config


def main() -> int:
    try:
        import pygame
    except ImportError:
        print(
            "Pygame belum terpasang. Jalankan:\n"
            "  python -m pip install -r requirements.txt"
        )
        return 1

    print(f"{config.WINDOW_TITLE} (Python {sys.version.split()[0]}, Pygame {pygame.__version__})")
    print("Scaffold siap! Implementasikan modul di solvers/ lalu bangun loop game di engine/.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
