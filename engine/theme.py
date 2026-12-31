"""Tema visual Stadium Broadcast dan tata letak UI Curve Strike (1280×720)."""

from __future__ import annotations

from pathlib import Path

import pygame

WIN_W = 1280
WIN_H = 720
FONTS_DIR = Path(__file__).resolve().parent.parent / "assets" / "fonts"

# ── Palet warna (Rich Night Stadium Broadcast — kontras tinggi & nyaman mata) ─
BG_APP = (6, 11, 21)            # #060B15
PANEL_BG = (13, 21, 38)         # #0D1526
PANEL_CARD = (19, 31, 54)       # #131F36
PANEL_BORDER = (38, 58, 90)     # #263A5A
PANEL_HOVER = (29, 46, 78)

SKY_TOP = (5, 12, 28)
SKY_MID = (12, 30, 62)
SKY_HORIZON = (22, 52, 92)
STADIUM_ROOF = (9, 18, 36)
STADIUM_TIER = (14, 27, 50)
LIGHT_GLOW = (185, 232, 255)

TURF_LIGHT = (24, 116, 66)
TURF_DARK = (16, 92, 53)
LINE_WHITE = (240, 250, 246)
GRID_FAINT = (165, 200, 235)

# Teks dengan kontras AA+ di atas latar biru-gelap agar mudah dibaca
TEXT_PRIMARY = (246, 249, 253)
TEXT_SECONDARY = (186, 202, 224)
TEXT_MUTED = (136, 154, 180)

ACCENT_RK4 = (0, 229, 255)      # Cyan (RK4)
ACCENT_EULER = (255, 86, 118)   # Coral Red (Euler / miss)
ACCENT_GOAL = (34, 197, 94)     # Emerald (Gol / Orde 2)
ACCENT_AMBER = (245, 158, 11)   # Amber (Monte Carlo / AI Coach)
ACCENT_SKY = (56, 189, 248)     # Sky (Turunan M6)
ACCENT_TEAL = (20, 184, 166)    # Teal (Akar M3)
ACCENT_VIOLET = (176, 148, 252) # Violet (Optimasi M10)

# ── Tata letak 2 panel (1280 × 720) ───────────────────────────────────────────
TOPBAR_RECT = pygame.Rect(16, 12, 888, 48)
VIEWPORT_RECT = pygame.Rect(16, 68, 888, 470)
TELEMETRY_RECT = pygame.Rect(16, 546, 888, 162)
SIDEBAR_RECT = pygame.Rect(920, 12, 344, 696)

# Pemetaan koordinat dunia (x ke kanan, y ke atas dari tanah) -> viewport
WORLD_X_MIN = -1.6
WORLD_X_MAX = 23.0
GROUND_PY = VIEWPORT_RECT.bottom - 56
SCALE_X = VIEWPORT_RECT.width / (WORLD_X_MAX - WORLD_X_MIN)  # ~36.10 px/m
SCALE_Y = 66.0


def world_to_screen(x: float, y: float) -> tuple[float, float]:
    px = VIEWPORT_RECT.left + (x - WORLD_X_MIN) * SCALE_X
    py = GROUND_PY - y * SCALE_Y
    return px, py


def load_font(
    size: int,
    *,
    bold: bool = False,
    mono: bool = False,
    heavy: bool = False,
) -> pygame.font.Font:
    """Muat berkas .ttf open-source dari `assets/fonts/` dengan fallback ke SysFont."""
    if mono:
        ttf = FONTS_DIR / ("DejaVuSansMono-Bold.ttf" if bold else "DejaVuSansMono.ttf")
        if ttf.exists():
            return pygame.font.Font(str(ttf), size)
        return pygame.font.SysFont(FontPack.MONO_CANDIDATES, size, bold=bold)

    ttf = FONTS_DIR / ("Roboto-Medium.ttf" if bold else "Roboto-Regular.ttf")
    if ttf.exists():
        font = pygame.font.Font(str(ttf), size)
        if heavy:
            font.set_bold(True)
        return font
    return pygame.font.SysFont(FontPack.SANS_CANDIDATES, size, bold=bold)


class FontPack:
    """Kumpulan font .ttf lokal (Roboto & DejaVu Sans Mono) agar konsisten lintas OS."""

    SANS_CANDIDATES = "tahoma,segoeui,trebuchetms,dejavusans,arial"
    MONO_CANDIDATES = "sfnsmono,menlo,consolas,dejavusansmono,couriernew"

    def __init__(self) -> None:
        self.banner = load_font(25, bold=True, heavy=True)
        self.title = load_font(19, bold=True, heavy=True)
        self.h2 = load_font(14, bold=True)
        self.body = load_font(13, bold=False)
        self.small = load_font(12, bold=False)
        self.small_b = load_font(12, bold=True)
        self.micro = load_font(11, bold=False)
        self.micro_b = load_font(11, bold=True)

        self.mono = load_font(12, bold=False, mono=True)
        self.mono_b = load_font(13, bold=True, mono=True)
        self.mono_lg = load_font(18, bold=True, mono=True)
        self.mono_sm = load_font(10, bold=False, mono=True)
