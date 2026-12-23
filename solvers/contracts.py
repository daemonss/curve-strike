"""Kontrak tipe data bersama antara solver numerik dan engine game.

Seluruh tim menyepakati struktur ini pada Hari 1 agar pengembangan
Modul 3/7, 6/8, dan 9/10 dapat berjalan paralel.
"""

from __future__ import annotations

from dataclasses import dataclass

# State ruang fase 2D: (x [m], y [m], vx [m/s], vy [m/s])
State = tuple[float, float, float, float]


@dataclass(frozen=True)
class RootResult:
    """Hasil pencarian akar sub-langkah (Modul 3)."""

    tau: float
    residual: float
    iterations: int
    converged: bool
    method: str


@dataclass(frozen=True)
class KickResult:
    """Hasil simulasi satu tendangan bebas (Modul 7 + Modul 3)."""

    times: list[float]
    states: list[State]
    outcome: str  # "goal" | "wall" | "over" | "short" | "ground" | "saved"
    wall_time: float | None = None
    wall_y: float | None = None
    goal_time: float | None = None
    goal_y: float | None = None
    crossing: RootResult | None = None


@dataclass(frozen=True)
class RegressionFit:
    """Hasil pencocokan model regresi untuk AI kiper (Modul 8)."""

    degree: int
    coeffs: tuple[float, ...]
    rmse: float
    r2: float
    y_pred_goal: float


@dataclass(frozen=True)
class MonteCarloResult:
    """Hasil simulasi stokastik peluang gol xG% (Modul 9)."""

    n_samples: int
    seed: int
    xg: float
    std_error: float
    goals: int
    wall_hits: int
    misses: int
    goal_ys: list[float]
    elapsed_ms: float


@dataclass(frozen=True)
class OptimStep:
    """Satu langkah optimasi AI Coach (Modul 10)."""

    candidate: tuple[float, float]  # (theta_deg, spin_rad_s)
    cost: float
    accepted: bool
    detail: str
