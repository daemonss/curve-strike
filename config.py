"""Konstanta fisika, geometri lapangan, dan konfigurasi eksperimen Curve Strike."""

from __future__ import annotations

import math

# ── Layar & tampilan ──────────────────────────────────────────────────────────
WINDOW_TITLE = "Curve Strike — Free-Kick Physics 2D"
WINDOW_SIZE = (1280, 720)
FPS = 60

# ── Konstanta fisika sepak bola (SI) ──────────────────────────────────────────
GRAVITY = 9.81          # m/s^2
BALL_MASS = 0.43        # kg (regulasi FIFA 410–450 g)
BALL_RADIUS = 0.11      # m (diameter 22 cm)
BALL_AREA = math.pi * BALL_RADIUS * BALL_RADIUS  # ~0.038013 m^2
AIR_DENSITY = 1.225     # kg/m^3
DRAG_COEFF = 0.25       # C_d tak berdimensi
KD = 0.5 * AIR_DENSITY * DRAG_COEFF * BALL_AREA / BALL_MASS  # ~0.013537 m^-1

# Gaya Magnus 2D: F_M = S0 * (omega x v), konvensi s > 0 topspin => omega_z = -s
MAGNUS_S0 = 0.0043      # kg
KM = MAGNUS_S0 / BALL_MASS  # 0.0100 (tak berdimensi)

DEFAULT_PHYSICS_PARAMS: dict[str, float] = {
    "g": GRAVITY,
    "kd": KD,
    "km": KM,
    "s": 15.0,  # rad/s (s > 0 topspin = menukik turun saat v_x > 0)
}

# ── Geometri lapangan (sumbu x ke kanan, y ke atas dari tanah) ───────────────
KICK_X = 0.0
KICK_Y = BALL_RADIUS           # 0.11 m
WALL_X = 9.15                  # m
WALL_HEIGHT = 1.95             # m
WALL_TOP_Y = WALL_HEIGHT + BALL_RADIUS  # 2.06 m (batas pusat bola kena pagar)
GOALKEEPER_X = 19.2            # m
GOALKEEPER_INIT_Y = 1.20       # m
GOAL_X = 20.0                  # m
CROSSBAR_HEIGHT = 2.44         # m
GOAL_MIN_Y = BALL_RADIUS       # 0.11 m
GOAL_MAX_Y = CROSSBAR_HEIGHT - BALL_RADIUS  # 2.33 m
TOP_BINS_MIN_Y = 1.70          # m

# ── Aturan permainan & skor ───────────────────────────────────────────────────
KICK_QUOTA = 5
SCORE_GOAL = 100
SCORE_TOP_BINS_BONUS = 50

# ── Parameter default & skenario eksperimen (sesuai proposal) ────────────────
DEFAULT_V0 = 26.0              # m/s
DEFAULT_THETA_DEG = 20.0       # derajat
DEFAULT_SPIN = 15.0            # rad/s
DEFAULT_DT = 0.05              # s
REF_DT = 0.001                 # s (acuan RK4 halus)
MAX_FLIGHT_TIME = 4.0          # s

# Modul 3 (Nirlanjar)
M3_TOL_TIME = 1e-6             # s (epsilon_t)
M3_TOL_POS = 1e-4              # m (epsilon_f)
M3_MAX_ITER = 100

# Modul 8 (Interpolasi & Regresi AI Kiper)
M8_SENSOR_COUNT = 10           # t = 0.00 s .. 0.45 s (dt = 0.05 s)
M8_SENSOR_NOISE = 0.04         # m (sigma Gaussian)
M8_SENSOR_SEED = 42
M8_TEST_SHOT = (25.0, 20.0, 20.0)  # (v0 m/s, theta deg, spin rad/s)

# Modul 9 (Monte Carlo)
M9_SAMPLE_OPTIONS = (100, 500, 1000)
M9_SIGMA_V0 = 0.8              # m/s
M9_SIGMA_THETA_DEG = 1.2       # derajat
M9_SIGMA_SPIN = 2.0            # rad/s
M9_DEFAULT_SEED = 1

# Modul 10 (Optimasi — AI Coach)
M10_THETA_BOUNDS = (10.0, 38.0)     # derajat
M10_SPIN_BOUNDS = (-30.0, 30.0)     # rad/s
M10_DEFAULT_V0 = 25.0               # m/s
M10_TARGET_Y = 2.05                 # m (pojok atas)
M10_SA_T0 = 0.70
M10_SA_GAMMA = 0.94
M10_MAX_ITER = 60
