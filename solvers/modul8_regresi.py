"""Modul 8 — Interpolasi Lagrange, Regresi Linear, dan Kuadrat Terkecil Orde 2.

Penanggung jawab: Anggota 2 (Telemetry, Preview & Keeper AI)

Catatan:
    - Interpolasi Lagrange hanya digunakan pada titik jangkar eksak (tanpa derau)
      untuk menggambar garis pratinjau mulus.
    - Regresi linear & kuadrat terkecil orde 2 digunakan AI kiper pada data sensor
      awal yang mengandung derau Gaussian.
"""

from __future__ import annotations

from solvers.contracts import RegressionFit


def interpolasi_lagrange(
    x_data: list[float], y_data: list[float], x_target: float
) -> float:
    """Evaluasi polinomial interpolasi Lagrange pada x_target."""
    raise NotImplementedError("TODO: implementasi interpolasi_lagrange (Modul 8).")


def regresi_linier(x_data: list[float], y_data: list[float]) -> tuple[float, float]:
    """Kembalikan (a, b) untuk model y = a + b*x."""
    raise NotImplementedError("TODO: implementasi regresi_linier (Modul 8).")


def kuadrat_terkecil_orde2(
    x_data: list[float], y_data: list[float]
) -> tuple[float, float, float]:
    """Kembalikan (a0, a1, a2) untuk y = a0 + a1*x + a2*x^2.

    Bentuk persamaan normal (A^T A) a = A^T y dan selesaikan dengan
    eliminasi Gauss + partial pivoting.
    """
    raise NotImplementedError("TODO: implementasi kuadrat_terkecil_orde2 (Modul 8).")


def evaluate_fit(
    x_data: list[float],
    y_data: list[float],
    x_goal: float,
    *,
    degree: int = 2,
) -> RegressionFit:
    """Cocokkan model orde 1 atau 2, hitung RMSE, R^2, dan prediksi y_hat(x_goal)."""
    raise NotImplementedError("TODO: implementasi evaluate_fit (Modul 8).")
