"""Modul 6 — Turunan Numerik (Beda Maju, Beda Mundur, dan Titik Tengah).

Penanggung jawab: Cipta Haidar (Telemetry, Preview & Keeper AI)
"""

from __future__ import annotations

import math


def _validate_step(step: float, name: str = "h") -> None:
    """Pastikan ukuran langkah bernilai hingga dan positif (> 0)."""
    if not math.isfinite(step) or step <= 0.0:
        raise ValueError(f"Ukuran langkah {name} harus bernilai hingga dan > 0.")


def beda_maju(f_i: float, f_next: float, h: float) -> float:
    """Hampiran turunan pertama beda maju O(h): [f(t+h) - f(t)] / h."""
    _validate_step(h, "h")
    return (f_next - f_i) / h


def beda_mundur(f_prev: float, f_i: float, h: float) -> float:
    """Hampiran turunan pertama beda mundur O(h): [f(t) - f(t-h)] / h."""
    _validate_step(h, "h")
    return (f_i - f_prev) / h


def beda_pusat(f_prev: float, f_next: float, h: float) -> float:
    """Hampiran turunan pertama beda pusat O(h^2): [f(t+h) - f(t-h)] / (2h)."""
    _validate_step(h, "h")
    return (f_next - f_prev) / (2.0 * h)


def _derivative_at(
    values: list[float],
    index: int,
    dt: float,
    interior_scheme: str,
) -> float:
    """Hitung turunan satu sumbu pada indeks ke-i sesuai aturan titik batas & dalam."""
    if index == 0:
        return beda_maju(values[0], values[1], dt)
    if index == len(values) - 1:
        return beda_mundur(values[-2], values[-1], dt)
    if interior_scheme == "central":
        return beda_pusat(values[index - 1], values[index + 1], dt)
    return beda_maju(values[index], values[index + 1], dt)


def compute_velocities(
    xs: list[float],
    ys: list[float],
    dt: float,
    *,
    interior_scheme: str = "central",
) -> list[tuple[float, float]]:
    """Hitung (vx, vy) dari data posisi diskrit berselang seragam dt.

    - Titik awal (i = 0): selalu beda maju.
    - Titik akhir (i = n - 1): selalu beda mundur.
    - Titik dalam (0 < i < n - 1): "central" (beda pusat) atau "forward" (beda maju).
    """
    _validate_step(dt, "dt")
    if len(xs) != len(ys):
        raise ValueError("Panjang xs dan ys harus sama.")
    if len(xs) < 2:
        raise ValueError("Minimal diperlukan 2 titik posisi untuk menghitung kecepatan.")
    if interior_scheme not in ("central", "forward"):
        raise ValueError(f"Skema titik dalam tidak dikenal: {interior_scheme}")

    return [
        (
            _derivative_at(xs, i, dt, interior_scheme),
            _derivative_at(ys, i, dt, interior_scheme),
        )
        for i in range(len(xs))
    ]


def speed_and_angle(vx: float, vy: float) -> tuple[float, float]:
    """Kembalikan (laju dalam km/jam, sudut datang dalam radian via atan2)."""
    return (3.6 * math.hypot(vx, vy), math.atan2(vy, vx))
