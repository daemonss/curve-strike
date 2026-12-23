"""Modul 3 — Solusi Persamaan Nirlanjar (Bisection, Secant, & Newton–Raphson).

Penanggung jawab: Anggota 1 (Physics Core)

Syarat henti (sesuai revisi proposal & Modul 3 Praktikum):
    - Bisection: berhenti saat (b - a) / 2 < tol_t  (menjaga prediksi iterasi ~16 untuk [0, 0.05] s).
    - Secant & Newton–Raphson: berhenti saat |f(tau)| < tol_f AND |tau_{k+1} - tau_k| < tol_t.
"""

from __future__ import annotations

from collections.abc import Callable

from solvers.contracts import RootResult


def bisection(
    f: Callable[[float], float],
    a: float,
    b: float,
    *,
    tol_t: float = 1e-6,
    max_iter: int = 100,
) -> RootResult:
    """Metode tertutup Bisection pada interval pengurung [a, b] dengan f(a)*f(b) <= 0."""
    raise NotImplementedError("TODO: implementasi bisection (Modul 3).")


def secant(
    f: Callable[[float], float],
    x0: float,
    x1: float,
    *,
    tol_t: float = 1e-6,
    tol_f: float = 1e-4,
    max_iter: int = 100,
    bounds: tuple[float, float] | None = None,
) -> RootResult:
    """Metode terbuka Secant dengan guard pembagi nol dan clamp opsional ke bounds."""
    raise NotImplementedError("TODO: implementasi secant (Modul 3).")


def newton_raphson(
    f: Callable[[float], float],
    df: Callable[[float], float],
    x0: float,
    *,
    tol_t: float = 1e-6,
    tol_f: float = 1e-4,
    max_iter: int = 100,
    bounds: tuple[float, float] | None = None,
) -> RootResult:
    """Metode terbuka Newton–Raphson (f'(tau) = vx(tau) atau vy(tau))."""
    raise NotImplementedError("TODO: implementasi newton_raphson (Modul 3).")
