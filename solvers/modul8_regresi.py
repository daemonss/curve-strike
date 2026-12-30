"""Modul 8 — Interpolasi Lagrange, Regresi Linear, dan Kuadrat Terkecil Orde 2.

Penanggung jawab: Cipta Haidar (Telemetry, Preview & Keeper AI)

Catatan:
    - Interpolasi Lagrange hanya digunakan pada titik jangkar eksak (tanpa derau)
      untuk menggambar garis pratinjau mulus.
    - Regresi linear & kuadrat terkecil orde 2 digunakan AI kiper pada data sensor
      awal yang mengandung derau Gaussian.
"""

from __future__ import annotations

import math

from solvers.contracts import RegressionFit


def _validate_xy(
    x_data: list[float],
    y_data: list[float],
    min_points: int,
) -> None:
    """Pastikan panjang x_data dan y_data sama serta memenuhi batas minimum titik."""
    if len(x_data) != len(y_data):
        raise ValueError("Panjang x_data dan y_data harus sama.")
    if len(x_data) < min_points:
        raise ValueError(f"Minimal diperlukan {min_points} titik data.")


def _solve_linear_gauss(
    matrix: list[list[float]],
    rhs: list[float],
) -> list[float]:
    """Selesaikan sistem linear Mx = rhs menggunakan eliminasi Gauss + partial pivoting."""
    n = len(rhs)
    aug = [list(matrix[r]) + [rhs[r]] for r in range(n)]

    for col in range(n):
        pivot_row = max(range(col, n), key=lambda r: abs(aug[r][col]))
        if abs(aug[pivot_row][col]) <= 1e-14:
            raise ValueError("Matriks persamaan normal singular; data x kurang bervariasi.")
        if pivot_row != col:
            aug[col], aug[pivot_row] = aug[pivot_row], aug[col]

        pivot = aug[col][col]
        for row in range(col + 1, n):
            factor = aug[row][col] / pivot
            aug[row][col] = 0.0
            for c in range(col + 1, n + 1):
                aug[row][c] -= factor * aug[col][c]

    solution = [0.0] * n
    for row in range(n - 1, -1, -1):
        remainder = sum(aug[row][c] * solution[c] for c in range(row + 1, n))
        solution[row] = (aug[row][n] - remainder) / aug[row][row]
    return solution


def _eval_poly(coeffs: tuple[float, ...], x: float) -> float:
    """Evaluasi polinomial a_0 + a_1*x + ... memakai skema Horner."""
    result = 0.0
    for coeff in reversed(coeffs):
        result = result * x + coeff
    return result


def interpolasi_lagrange(
    x_data: list[float], y_data: list[float], x_target: float
) -> float:
    """Evaluasi polinomial interpolasi Lagrange pada x_target."""
    _validate_xy(x_data, y_data, min_points=1)
    n = len(x_data)
    for i in range(n):
        for j in range(i + 1, n):
            if abs(x_data[i] - x_data[j]) <= 1e-15:
                raise ValueError("Titik x_data harus unik untuk interpolasi Lagrange.")

    total = 0.0
    for i in range(n):
        basis = 1.0
        x_i = x_data[i]
        for j in range(n):
            if i != j:
                basis *= (x_target - x_data[j]) / (x_i - x_data[j])
        total += y_data[i] * basis
    return float(total)


def regresi_linier(x_data: list[float], y_data: list[float]) -> tuple[float, float]:
    """Kembalikan (a, b) untuk model y = a + b*x."""
    _validate_xy(x_data, y_data, min_points=2)
    n = len(x_data)
    x_mean = sum(x_data) / n
    y_mean = sum(y_data) / n

    sxx = sum((x - x_mean) ** 2 for x in x_data)
    if sxx <= 1e-24 * max(1.0, x_mean * x_mean):
        raise ValueError("Varians x_data bernilai nol; regresi linear tidak terdefinisi.")

    sxy = sum((x - x_mean) * (y - y_mean) for x, y in zip(x_data, y_data))
    b = sxy / sxx
    a = y_mean - b * x_mean
    return (float(a), float(b))


def kuadrat_terkecil_orde2(
    x_data: list[float], y_data: list[float]
) -> tuple[float, float, float]:
    """Kembalikan (a0, a1, a2) untuk y = a0 + a1*x + a2*x^2.

    Bentuk persamaan normal (A^T A) a = A^T y dan selesaikan dengan
    eliminasi Gauss + partial pivoting.
    """
    _validate_xy(x_data, y_data, min_points=3)

    ata = [[0.0, 0.0, 0.0] for _ in range(3)]
    aty = [0.0, 0.0, 0.0]
    for x, y in zip(x_data, y_data):
        row = (1.0, x, x * x)
        for r in range(3):
            aty[r] += row[r] * y
            for c in range(3):
                ata[r][c] += row[r] * row[c]

    a0, a1, a2 = _solve_linear_gauss(ata, aty)
    return (float(a0), float(a1), float(a2))


def evaluate_fit(
    x_data: list[float],
    y_data: list[float],
    x_goal: float,
    *,
    degree: int = 2,
) -> RegressionFit:
    """Cocokkan model orde 1 atau 2, hitung RMSE, R^2, dan prediksi y_hat(x_goal)."""
    if degree == 1:
        coeffs: tuple[float, ...] = regresi_linier(x_data, y_data)
    elif degree == 2:
        coeffs = kuadrat_terkecil_orde2(x_data, y_data)
    else:
        raise ValueError(f"Derajat regresi harus 1 atau 2, bukan {degree}.")

    n = len(y_data)
    preds = [_eval_poly(coeffs, x) for x in x_data]
    sse = sum((y - y_hat) ** 2 for y, y_hat in zip(y_data, preds))
    rmse = math.sqrt(sse / n)

    y_mean = sum(y_data) / n
    sst = sum((y - y_mean) ** 2 for y in y_data)
    if sst == 0.0:
        r2 = 1.0 if sse <= 1e-24 else 0.0
    else:
        r2 = 1.0 - sse / sst

    y_pred_goal = _eval_poly(coeffs, x_goal)
    return RegressionFit(
        degree=degree,
        coeffs=coeffs,
        rmse=rmse,
        r2=r2,
        y_pred_goal=y_pred_goal,
    )
