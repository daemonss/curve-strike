"""Modul 6 — Turunan Numerik (Beda Maju, Beda Mundur, dan Titik Tengah).

Penanggung jawab: Anggota 2 (Telemetry, Preview & Keeper AI)
"""

from __future__ import annotations


def beda_maju(f_i: float, f_next: float, h: float) -> float:
    """Hampiran turunan pertama beda maju O(h): [f(t+h) - f(t)] / h."""
    raise NotImplementedError("TODO: implementasi beda_maju (Modul 6).")


def beda_mundur(f_prev: float, f_i: float, h: float) -> float:
    """Hampiran turunan pertama beda mundur O(h): [f(t) - f(t-h)] / h."""
    raise NotImplementedError("TODO: implementasi beda_mundur (Modul 6).")


def beda_pusat(f_prev: float, f_next: float, h: float) -> float:
    """Hampiran turunan pertama beda pusat O(h^2): [f(t+h) - f(t-h)] / (2h)."""
    raise NotImplementedError("TODO: implementasi beda_pusat (Modul 6).")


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
    raise NotImplementedError("TODO: implementasi compute_velocities (Modul 6).")


def speed_and_angle(vx: float, vy: float) -> tuple[float, float]:
    """Kembalikan (laju dalam km/jam, sudut datang dalam radian via atan2)."""
    raise NotImplementedError("TODO: implementasi speed_and_angle (Modul 6).")
