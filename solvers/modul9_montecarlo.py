"""Modul 9 — Metode Monte Carlo (Estimasi Peluang Gol xG% Ter-vektorisasi).

Penanggung jawab: Muhammad Arrafi Reva Razqana Arassy (Pre-Kick Analytics & AI Coach)

Urutan pembangkitan acak wajib (agar hasil N=5, seed=1 sesuai proposal):
    rng = numpy.random.default_rng(seed)
    v0_arr    = rng.normal(v0, sigma_v0, size=n_samples)
    theta_arr = rng.normal(theta_deg, sigma_theta_deg, size=n_samples)
    spin_arr  = rng.normal(spin, sigma_spin, size=n_samples)
"""

from __future__ import annotations

import math
import time

import numpy as np

import config
from solvers.contracts import MonteCarloResult


def _derivatives_vec(
    states: np.ndarray,
    spins: np.ndarray,
    *,
    g: float = config.GRAVITY,
    kd: float = config.KD,
    km: float = config.KM,
) -> np.ndarray:
    """Hitung turunan gerak bola 2D ter-vektorisasi untuk array state (M, 4).

    Menggunakan persamaan fisika dan konstanta yang identik dengan Modul 7
    (`solvers.modul7_pdb.derivatives`) agar konsisten sebagai satu sumber fisika.
    """
    vx = states[:, 2]
    vy = states[:, 3]
    speed = np.hypot(vx, vy)
    ax = -kd * speed * vx + km * spins * vy
    ay = -g - kd * speed * vy - km * spins * vx
    return np.column_stack((vx, vy, ax, ay))


def _rk4_step_vec(
    states: np.ndarray,
    dt: float,
    spins: np.ndarray,
    *,
    g: float = config.GRAVITY,
    kd: float = config.KD,
    km: float = config.KM,
) -> np.ndarray:
    """Satu langkah RK4 klasik ter-vektorisasi untuk array state (M, 4)."""
    if dt == 0.0:
        return states.copy()

    k1 = _derivatives_vec(states, spins, g=g, kd=kd, km=km)
    k2 = _derivatives_vec(states + 0.5 * dt * k1, spins, g=g, kd=kd, km=km)
    k3 = _derivatives_vec(states + 0.5 * dt * k2, spins, g=g, kd=kd, km=km)
    k4 = _derivatives_vec(states + dt * k3, spins, g=g, kd=kd, km=km)
    return states + (dt / 6.0) * (k1 + 2.0 * k2 + 2.0 * k3 + k4)


def estimate_xg_mc(
    v0: float,
    theta_deg: float,
    spin: float,
    *,
    n_samples: int = 1000,
    seed: int = config.M9_DEFAULT_SEED,
    sigma_v0: float = config.M9_SIGMA_V0,
    sigma_theta_deg: float = config.M9_SIGMA_THETA_DEG,
    sigma_spin: float = config.M9_SIGMA_SPIN,
    dt: float = config.DEFAULT_DT,
) -> MonteCarloResult:
    """Simulasikan N tendangan secara ter-vektorisasi NumPy (N, 4) dengan RK4.

    Memodelkan ketidakpastian eksekusi pemain (kecepatan awal, sudut elevasi,
    dan spin) dengan distribusi Gaussian, lalu menghitung peluang gol (xG)
    beserta galat baku standar SE = sqrt(p_hat * (1 - p_hat) / N).
    """
    if n_samples <= 0:
        raise ValueError(f"n_samples harus lebih besar dari 0, diterima: {n_samples}")
    if dt <= 0.0:
        raise ValueError(f"dt harus lebih besar dari 0, diterima: {dt}")
    if sigma_v0 < 0.0 or sigma_theta_deg < 0.0 or sigma_spin < 0.0:
        raise ValueError("Simpangan baku (sigma_v0, sigma_theta_deg, sigma_spin) tidak boleh negatif.")

    t_start = time.perf_counter()

    # Urutan pembangkitan acak wajib sesuai kontrak & proposal
    rng = np.random.default_rng(seed)
    v0_arr = rng.normal(v0, sigma_v0, size=n_samples)
    theta_rad = np.radians(rng.normal(theta_deg, sigma_theta_deg, size=n_samples))
    spin_arr = rng.normal(spin, sigma_spin, size=n_samples)

    states = np.column_stack(
        (
            np.full(n_samples, config.KICK_X, dtype=np.float64),
            np.full(n_samples, config.KICK_Y, dtype=np.float64),
            v0_arr * np.cos(theta_rad),
            v0_arr * np.sin(theta_rad),
        )
    )

    active = np.ones(n_samples, dtype=bool)
    wall_checked = np.zeros(n_samples, dtype=bool)
    hit_wall = np.zeros(n_samples, dtype=bool)
    goals = np.zeros(n_samples, dtype=bool)
    goal_ys = np.full(n_samples, np.nan, dtype=np.float64)

    max_steps = max(1, int(config.MAX_FLIGHT_TIME / dt))
    for _ in range(max_steps):
        active_idx = np.flatnonzero(active)
        if active_idx.size == 0:
            break

        cur = states[active_idx]
        nxt = _rk4_step_vec(cur, dt, spin_arr[active_idx])

        # 1. Cek perpotongan bidang pagar betis (x = WALL_X = 9.15 m)
        cross_wall = (~wall_checked[active_idx]) & (cur[:, 0] <= config.WALL_X) & (nxt[:, 0] >= config.WALL_X)
        if cross_wall.any():
            cw_local = np.flatnonzero(cross_wall)
            cw_global = active_idx[cw_local]
            dx = nxt[cw_local, 0] - cur[cw_local, 0]
            frac = np.where(dx != 0.0, (config.WALL_X - cur[cw_local, 0]) / np.where(dx != 0.0, dx, 1.0), 0.0)
            y_wall = cur[cw_local, 1] + frac * (nxt[cw_local, 1] - cur[cw_local, 1])

            wall_checked[cw_global] = True
            blocked = y_wall <= config.WALL_TOP_Y
            if blocked.any():
                blocked_global = cw_global[blocked]
                hit_wall[blocked_global] = True
                active[blocked_global] = False

        # 2. Cek perpotongan garis gawang (x = GOAL_X = 20.0 m) bagi sampel yang masih aktif
        still_active_local = active[active_idx]
        cross_goal = still_active_local & (nxt[:, 0] >= config.GOAL_X)
        if cross_goal.any():
            cg_local = np.flatnonzero(cross_goal)
            cg_global = active_idx[cg_local]
            dx = nxt[cg_local, 0] - cur[cg_local, 0]
            frac = np.where(dx != 0.0, (config.GOAL_X - cur[cg_local, 0]) / np.where(dx != 0.0, dx, 1.0), 0.0)
            y_goal = cur[cg_local, 1] + frac * (nxt[cg_local, 1] - cur[cg_local, 1])

            goal_ys[cg_global] = y_goal
            goals[cg_global] = (y_goal >= config.GOAL_MIN_Y) & (y_goal <= config.GOAL_MAX_Y)
            active[cg_global] = False

        # 3. Nonaktifkan bola yang sudah jatuh di bawah tanah (y < 0)
        below_ground = active[active_idx] & (nxt[:, 1] < 0.0)
        if below_ground.any():
            active[active_idx[below_ground]] = False

        # Perbarui state untuk bola yang tetap terbang
        keep_local = active[active_idx]
        if keep_local.any():
            states[active_idx[keep_local]] = nxt[keep_local]

    goal_count = int(goals.sum())
    wall_count = int(hit_wall.sum())
    miss_count = n_samples - goal_count - wall_count
    xg = goal_count / n_samples
    std_error = math.sqrt(xg * (1.0 - xg) / n_samples)
    goal_ys_list = [float(y) for y in goal_ys[np.isfinite(goal_ys)]]
    elapsed_ms = (time.perf_counter() - t_start) * 1000.0

    return MonteCarloResult(
        n_samples=n_samples,
        seed=seed,
        xg=xg,
        std_error=std_error,
        goals=goal_count,
        wall_hits=wall_count,
        misses=miss_count,
        goal_ys=goal_ys_list,
        elapsed_ms=elapsed_ms,
    )
