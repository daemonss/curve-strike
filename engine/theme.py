"""Tema visual Stadium Broadcast dan tata letak UI Curve Strike (1280×720)."""

from __future__ import annotations

import pygame

WIN_W = 1280
WIN_H = 720

# ── Palet warna (Rich Night Stadium Broadcast) ───────────────────────────────
BG_APP = (6, 11, 21)            # #060B15
PANEL_BG = (13, 21, 38)         # #0D1526
PANEL_CARD = (18, 29, 51)       # #121D33
PANEL_BORDER = (34, 52, 82)     # #223452
PANEL_HOVER = (27, 42, 72)

SKY_TOP = (5, 12, 28)
SKY_MID = (12, 30, 62)
SKY_HORIZON = (22, 52, 92)
STADIUM_ROOF = (9, 18, 36)
STADIUM_TIER = (14, 27, 50)
LIGHT_GLOW = (185, 232, 255)

TURF_LIGHT = (24, 116, 66)      # Lebih segar & kontras seperti rumput stadion malam
TURF_DARK = (16, 92, 53)
LINE_WHITE = (240, 250, 246)
GRID_FAINT = (165, 200, 235)

TEXT_PRIMARY = (244, 248, 252)
TEXT_SECONDARY = (156, 173, 196)
TEXT_MUTED = (104, 121, 146)

ACCENT_RK4 = (0, 229, 255)      # Cyan (RK4)
ACCENT_EULER = (255, 77, 109)   # Coral Red (Euler / miss)
ACCENT_GOAL = (34, 197, 94)     # Emerald (Gol / Orde 2)
ACCENT_AMBER = (245, 158, 11)   # Amber (Monte Carlo / AI Coach)
ACCENT_SKY = (56, 189, 248)     # Sky (Turunan M6)
ACCENT_TEAL = (20, 184, 166)    # Teal (Akar M3)
ACCENT_VIOLET = (167, 139, 250) # Violet (Optimasi M10)

# ── Tata letak 2 panel (1280 × 720) ───────────────────────────────────────────
TOPBAR_RECT = pygame.Rect(16, 12, 896, 48)
VIEWPORT_RECT = pygame.Rect(16, 68, 896, 474)
TELEMETRY_RECT = pygame.Rect(16, 550, 896, 158)
SIDEBAR_RECT = pygame.Rect(928, 12, 336, 696)

# Pemetaan koordinat dunia (x ke kanan, y ke atas dari tanah) -> viewport
WORLD_X_MIN = -1.6
WORLD_X_MAX = 23.0
GROUND_PY = VIEWPORT_RECT.bottom - 58
SCALE_X = VIEWPORT_RECT.width / (WORLD_X_MAX - WORLD_X_MIN)  # ~36.42 px/m
SCALE_Y = 66.0


def world_to_screen(x: float, y: float) -> tuple[float, float]:
    px = VIEWPORT_RECT.left + (x - WORLD_X_MIN) * SCALE_X
    py = GROUND_PY - y * SCALE_Y
    return px, py


class FontPack:
    """Kumpulan font lintas platform (tanpa aset eksternal wajib)."""

    def __init__(self) -> None:
        sans_candidates = "helveticaneue,avenirnext,segoeui,dejavusans,arial"
        mono_candidates = "menlo,consolas,dejavusansmono,couriernew"

        def load(candidates: str, size: int, bold: bool = False) -> pygame.font.Font:
            return pygame.font.SysFont(candidates, size, bold=bold)

        self.banner = load(sans_candidates, 24, bold=True)
        self.title = load(sans_candidates, 18, bold=True)
        self.h2 = load(sans_candidates, 13, bold=True)
        self.body = load(sans_candidates, 13, bold=False)
        self.small = load(sans_candidates, 11, bold=False)
        self.small_b = load(sans_candidates, 11, bold=True)
        self.micro = load(sans_candidates, 10, bold=False)
        self.micro_b = load(sans_candidates, 10, bold=True)

        self.mono = load(mono_candidates, 12, bold=False)
        self.mono_b = load(mono_candidates, 13, bold=True)
        self.mono_lg = load(mono_candidates, 18, bold=True)
        self.mono_sm = load(mono_candidates, 10, bold=False)
