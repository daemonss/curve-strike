"""Modul 3 — Solusi Persamaan Nirlanjar (Bisection, Secant, & Newton–Raphson).

Penanggung jawab: Dimas Artha Harfianto (Physics Core)
"""

from __future__ import annotations

from collections.abc import Callable

from solvers.contracts import RootResult


def _clamp(val: float, bounds: tuple[float, float] | None) -> float:
    if bounds is None:
        return val
    return max(bounds[0], min(bounds[1], val))


def bisection(
    f: Callable[[float], float],
    a: float,
    b: float,
    *,
    tol_t: float = 1e-6,
    max_iter: int = 100,
) -> RootResult:
    """Metode tertutup Bisection pada interval pengurung [a, b] dengan f(a)*f(b) <= 0."""
    fa = f(a)
    fb = f(b)
    if fa == 0.0:
        return RootResult(tau=a, residual=0.0, iterations=0, converged=True, method="bisection")
    if fb == 0.0:
        return RootResult(tau=b, residual=0.0, iterations=0, converged=True, method="bisection")
    if fa * fb > 0.0:
        raise ValueError("Interval [a, b] tidak mengurung akar (f(a)*f(b) > 0).")

    c = 0.5 * (a + b)
    fc = f(c)
    for it in range(1, max_iter + 1):
        c = 0.5 * (a + b)
        fc = f(c)
        if 0.5 * (b - a) < tol_t:
            return RootResult(
                tau=c, residual=abs(fc), iterations=it, converged=True, method="bisection"
            )
        if fa * fc < 0.0:
            b, fb = c, fc
        else:
            a, fa = c, fc

    return RootResult(
        tau=c, residual=abs(fc), iterations=max_iter, converged=False, method="bisection"
    )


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
    f0 = f(x0)
    f1 = f(x1)
    for it in range(1, max_iter + 1):
        denom = f1 - f0
        if abs(denom) < 1e-12:
            return RootResult(
                tau=x1, residual=abs(f1), iterations=it, converged=False, method="secant"
            )
        x2 = _clamp(x1 - f1 * (x1 - x0) / denom, bounds)
        f2 = f(x2)
        if abs(f2) < tol_f and abs(x2 - x1) < tol_t:
            return RootResult(
                tau=x2, residual=abs(f2), iterations=it, converged=True, method="secant"
            )
        x0, f0 = x1, f1
        x1, f1 = x2, f2

    return RootResult(
        tau=x1, residual=abs(f1), iterations=max_iter, converged=False, method="secant"
    )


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
    x = x0
    fx = f(x)
    for it in range(1, max_iter + 1):
        dfx = df(x)
        if abs(dfx) < 1e-12:
            return RootResult(
                tau=x, residual=abs(fx), iterations=it, converged=False, method="newton"
            )
        x_next = _clamp(x - fx / dfx, bounds)
        fx_next = f(x_next)
        if abs(fx_next) < tol_f and abs(x_next - x) < tol_t:
            return RootResult(
                tau=x_next, residual=abs(fx_next), iterations=it, converged=True, method="newton"
            )
        x, fx = x_next, fx_next

    return RootResult(
        tau=x, residual=abs(fx), iterations=max_iter, converged=False, method="newton"
    )