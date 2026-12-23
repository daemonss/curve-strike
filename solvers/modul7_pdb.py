"""Modul 7 — Solusi Persamaan Diferensial Biasa (Euler eksplisit & RK4 klasik).

Penanggung jawab: Anggota 1 (Physics Core)

Model 2D (x ke kanan, y ke atas):
    dx/dt  = vx
    dy/dt  = vy
    dvx/dt = -kd * |v| * vx + km * s * vy
    dvy/dt = -g - kd * |v| * vy - km * s * vx

Konvensi tanda spin:
    s > 0 adalah topspin (putar searah jarum jam saat vx > 0 -> menukik turun).
    s < 0 adalah backspin (mengapung).
"""

from __future__ import annotations

from solvers.contracts import KickResult, State


def derivatives(state: State, params: dict[str, float]) -> State:
    """Hitung turunan (dx/dt, dy/dt, dvx/dt, dvy/dt) sebagai satu sumber fisika bersama.

    Digunakan juga oleh Modul 3 (zero-crossing) dan acuan model vektorisasi Modul 9.
    """
    raise NotImplementedError("TODO: implementasi derivatives (Modul 7).")


def euler_step(state: State, dt: float, params: dict[str, float]) -> State:
    """Satu langkah metode Euler eksplisit — O(dt).

    Jika dt == 0, kembalikan state awal tanpa mengubah params.
    """
    raise NotImplementedError("TODO: implementasi euler_step (Modul 7).")


def rk4_step(state: State, dt: float, params: dict[str, float]) -> State:
    """Satu langkah metode Runge–Kutta orde 4 klasik — O(dt^4).

    Gunakan bobot (1, 2, 2, 1) / 6 dan kembalikan state awal jika dt == 0.
    """
    raise NotImplementedError("TODO: implementasi rk4_step (Modul 7).")


def simulate_kick(
    v0: float,
    theta_deg: float,
    spin: float,
    *,
    method: str = "rk4",
    dt: float = 0.05,
    root_method: str = "secant",
) -> KickResult:
    """Simulasikan satu tendangan bebas dari (0, r) hingga melewati gawang/pagar/tanah.

    Args:
        v0: Kecepatan awal bola (m/s).
        theta_deg: Sudut elevasi tendangan (derajat).
        spin: Putaran bola s (rad/s; positif = topspin).
        method: "euler" atau "rk4".
        dt: Ukuran langkah waktu (s).
        root_method: Metode Modul 3 ("bisection", "secant", atau "newton").
    """
    raise NotImplementedError("TODO: implementasi simulate_kick (Modul 7 + Modul 3).")
