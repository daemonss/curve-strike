"""Uji unit Modul 9 — Metode Monte Carlo (xG% Ter-vektorisasi)."""

import math

import numpy as np
import pytest

import config
from solvers import modul7_pdb, modul9_montecarlo


def test_vectorized_physics_matches_modul7_scalar() -> None:
    """Pastikan turunan dan langkah RK4 vektor Modul 9 identik dengan Modul 7."""
    samples = [
        ((0.0, 0.11, 24.432, 8.893), 15.0),
        ((9.15, 2.41, 19.800, 1.250), 25.0),
        ((15.0, 2.10, 17.500, -2.800), -18.0),
    ]
    states = np.array([s for s, _ in samples], dtype=np.float64)
    spins = np.array([sp for _, sp in samples], dtype=np.float64)

    vec_deriv = modul9_montecarlo._derivatives_vec(states, spins)
    vec_next = modul9_montecarlo._rk4_step_vec(states, 0.05, spins)

    for idx, (state, spin) in enumerate(samples):
        params = {"g": config.GRAVITY, "kd": config.KD, "km": config.KM, "s": spin}
        scalar_deriv = modul7_pdb.derivatives(state, params)
        scalar_next = modul7_pdb.rk4_step(state, 0.05, params)
        for col in range(4):
            assert math.isclose(float(vec_deriv[idx, col]), scalar_deriv[col], abs_tol=1e-12)
            assert math.isclose(float(vec_next[idx, col]), scalar_next[col], abs_tol=1e-12)


def test_xg_mc_seed_1_reference_n5_and_n1000() -> None:
    """Verifikasi acuan proposal: (26 m/s, 20 deg, 15 rad/s), sigma=(0.8, 1.2, 2.0), seed=1."""
    res5 = modul9_montecarlo.estimate_xg_mc(
        26.0,
        20.0,
        15.0,
        n_samples=5,
        seed=1,
        sigma_v0=0.8,
        sigma_theta_deg=1.2,
        sigma_spin=2.0,
        dt=0.05,
    )
    assert res5.n_samples == 5
    assert res5.seed == 1
    assert res5.goals == 2
    assert res5.wall_hits == 0
    assert res5.misses == 3
    assert res5.goals + res5.wall_hits + res5.misses == res5.n_samples
    assert math.isclose(res5.xg, 0.40, abs_tol=1e-12)
    assert math.isclose(res5.std_error, math.sqrt(0.40 * 0.60 / 5), abs_tol=1e-12)
    assert len(res5.goal_ys) == 5

    res1000 = modul9_montecarlo.estimate_xg_mc(
        26.0,
        20.0,
        15.0,
        n_samples=1000,
        seed=1,
        sigma_v0=0.8,
        sigma_theta_deg=1.2,
        sigma_spin=2.0,
        dt=0.05,
    )
    assert res1000.goals == 644
    assert res1000.goals + res1000.wall_hits + res1000.misses == 1000
    assert math.isclose(res1000.xg, 0.644, abs_tol=1e-12)
    assert math.isclose(res1000.std_error, math.sqrt(0.644 * 0.356 / 1000), abs_tol=1e-12)
    assert res1000.elapsed_ms < 500.0


def test_xg_mc_reproducibility_and_seed_sensitivity() -> None:
    """Seed yang sama menghasilkan output identik; seed berbeda menghasilkan sampel berbeda."""
    r1 = modul9_montecarlo.estimate_xg_mc(26.0, 20.0, 15.0, n_samples=200, seed=7)
    r2 = modul9_montecarlo.estimate_xg_mc(26.0, 20.0, 15.0, n_samples=200, seed=7)
    r3 = modul9_montecarlo.estimate_xg_mc(26.0, 20.0, 15.0, n_samples=200, seed=99)

    assert r1.goals == r2.goals
    assert r1.wall_hits == r2.wall_hits
    assert r1.misses == r2.misses
    assert r1.xg == r2.xg
    assert r1.goal_ys == r2.goal_ys
    assert r1.goal_ys != r3.goal_ys


def test_xg_mc_variance_shrinks_with_more_samples() -> None:
    """Uji A vs B (N=100 vs N=1000, 10 seed): simpangan baku menyusut seiring O(1/sqrt(N))."""
    xgs_100 = [
        modul9_montecarlo.estimate_xg_mc(26.0, 20.0, 15.0, n_samples=100, seed=s).xg
        for s in range(1, 11)
    ]
    xgs_1000 = [
        modul9_montecarlo.estimate_xg_mc(26.0, 20.0, 15.0, n_samples=1000, seed=s).xg
        for s in range(1, 11)
    ]

    sd_100 = float(np.std(xgs_100, ddof=1))
    sd_1000 = float(np.std(xgs_1000, ddof=1))
    assert sd_1000 < sd_100
    assert sd_100 / sd_1000 > 2.0


def test_xg_mc_zero_noise_matches_deterministic_kick() -> None:
    """Saat seluruh sigma = 0, tendangan gol deterministik menghasilkan xG = 1.0."""
    res_goal = modul9_montecarlo.estimate_xg_mc(
        26.0, 20.0, 15.0, n_samples=20, seed=1, sigma_v0=0.0, sigma_theta_deg=0.0, sigma_spin=0.0
    )
    assert res_goal.goals == 20
    assert math.isclose(res_goal.xg, 1.0)
    assert math.isclose(res_goal.std_error, 0.0)

    # Sudut sangat rendah menabrak pagar -> seluruh sampel wall_hits
    res_wall = modul9_montecarlo.estimate_xg_mc(
        25.0, 10.0, 20.0, n_samples=20, seed=1, sigma_v0=0.0, sigma_theta_deg=0.0, sigma_spin=0.0
    )
    assert res_wall.wall_hits == 20
    assert res_wall.goals == 0
    assert math.isclose(res_wall.xg, 0.0)


def test_xg_mc_invalid_arguments_raise() -> None:
    """Validasi masukan tidak sah melempar ValueError."""
    with pytest.raises(ValueError):
        modul9_montecarlo.estimate_xg_mc(26.0, 20.0, 15.0, n_samples=0)
    with pytest.raises(ValueError):
        modul9_montecarlo.estimate_xg_mc(26.0, 20.0, 15.0, n_samples=-5)
    with pytest.raises(ValueError):
        modul9_montecarlo.estimate_xg_mc(26.0, 20.0, 15.0, dt=0.0)
    with pytest.raises(ValueError):
        modul9_montecarlo.estimate_xg_mc(26.0, 20.0, 15.0, sigma_v0=-0.1)
