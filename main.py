"""Entry point Curve Strike — Free-Kick Physics 2D."""

from __future__ import annotations

import argparse
import os
import warnings


def main() -> int:
    # Redam warning deprecation internal pygame/pkg_resources pada Python 3.13 + setuptools>=81
    warnings.filterwarnings("ignore", message="pkg_resources is deprecated.*", category=UserWarning)
    os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")

    parser = argparse.ArgumentParser(description="Curve Strike — Free-Kick Physics 2D")
    parser.add_argument(
        "--screenshot",
        metavar="PATH",
        help="Render satu frame UI ke file PNG tanpa membuka jendela.",
    )
    parser.add_argument(
        "--screen",
        choices=("menu", "guide", "play"),
        default=None,
        help="Layar awal (default: 'menu' saat interaktif, 'play' saat --screenshot).",
    )
    parser.add_argument(
        "--mute",
        action="store_true",
        help="Jalankan game tanpa efek suara (SFX).",
    )
    args = parser.parse_args()

    try:
        from engine.app import run
    except ImportError as exc:
        print(
            f"Dependensi belum lengkap ({exc}). Jalankan:\n"
            "  python -m pip install -r requirements.txt"
        )
        return 1

    initial = args.screen if args.screen else ("play" if args.screenshot else "menu")
    return run(screenshot_path=args.screenshot, initial_screen=initial, mute=args.mute)


if __name__ == "__main__":
    raise SystemExit(main())
