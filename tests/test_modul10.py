"""Uji unit Modul 10 — Optimasi: Gradient Descent, Newton, dan Simulated Annealing."""

import math
import random

import pytest

import config
from solvers import modul10_optimasi


def _quadratic_convex(z: tuple[float, float]) -> float:
    """Fungsi kuadratik cembung analitik dengan minimum global di (0.60, 0.30)."""
    return (z[0] - 0.60) ** 2 + 2.0 * ((z[1] - 0.30) ** 2)


def _quadratic_concave(z: tuple[float, float]) -> float:
    """Fungsi cekung murni (H00 < 0, det > 0) untuk menguji syarat Sylvester Newton."""
    return -((z[0] - 0.50) ** 2) - ((z[1] - 0.50) ** 2)


def _quadratic_saddle(z: tuple[float, float]) -> float:
    """Fungsi pelana (H00 > 0, det < 0) untuk menguji syarat Sylvester Newton."""
    return (z[0] - 0.50) ** 2 - (z[1] - 0.50) ** 2


def test_softplus_wall_penalty_properties_and_overflow_safety() -> None:
    """Pastikan penalti pagar mulus, tak-negatif, monoton naik, dan aman dari overflow."""
    beta = 6.0
    # Pada d = 0: [ln(2) / beta]^2
    expected_zero = (math.log(2.0) / beta) ** 2
    assert math.isclose(modul10_optimasi.softplus_wall_penalty(0.0, beta=beta), expected_zero, rel_tol=1e-12)

    # Monoton naik: melampaui pagar (d < 0) << mengenai pagar (d > 0)
    p_clear = modul10_optimasi.softplus_wall_penalty(-1.0, beta=beta)
    p_touch = modul10_optimasi.softplus_wall_penalty(0.0, beta=beta)
    p_hit = modul10_optimasi.softplus_wall_penalty(1.0, beta=beta)
    assert 0.0 <= p_clear < p_touch < p_hit

    # Aman untuk nilai ekstrem tanpa OverflowError
    assert math.isclose(modul10_optimasi.softplus_wall_penalty(100.0, beta=beta), 10000.0, rel_tol=1e-12)
    assert modul10_optimasi.softplus_wall_penalty(-100.0, beta=beta) == 0.0

    with pytest.raises(ValueError):
        modul10_optimasi.softplus_wall_penalty(0.5, beta=0.0)


def test_normalization_roundtrip() -> None:
    """Normalisasi dan denormalisasi domain (theta, spin) <-> [0, 1]^2 bersifat invers."""
    theta_in, spin_in = 24.0, 15.0
    z = modul10_optimasi.normalize_params(theta_in, spin_in)
    assert 0.0 <= z[0] <= 1.0
    assert 0.0 <= z[1] <= 1.0
    theta_out, spin_out = modul10_optimasi.denormalize_params(z)
    assert math.isclose(theta_out, theta_in, abs_tol=1e-12)
    assert math.isclose(spin_out, spin_in, abs_tol=1e-12)


def test_cost_function_prefers_clean_top_bins_over_wall_hit() -> None:
    """Tendangan melewati pagar ke pojok atas memiliki biaya jauh lebih rendah dari menabrak pagar."""
    cost_wall = modul10_optimasi.cost_function(14.0, 20.0, v0=25.0)
    cost_clean = modul10_optimasi.cost_function(25.8, 30.0, v0=25.0)
    assert math.isfinite(cost_wall) and math.isfinite(cost_clean)
    assert cost_clean < cost_wall
    assert cost_clean < 0.5


def test_gradient_descent_step_analytical_and_clamping() -> None:
    """Satu langkah GD menurunkan biaya sesuai hitung manual dan menjaga z in [0, 1]^2."""
    z0 = (0.20, 0.70)
    rate = 0.10
    step = modul10_optimasi.gradient_descent_step(z0, _quadratic_convex, rate)

    # Gradien eksak di (0.20, 0.70): g0 = 2*(0.2 - 0.6) = -0.8, g1 = 4*(0.7 - 0.3) = 1.6
    # z_new = (0.20 - 0.1*(-0.8), 0.70 - 0.1*1.6) = (0.28, 0.54)
    assert step.accepted is True
    assert math.isclose(step.candidate[0], 0.28, abs_tol=1e-9)
    assert math.isclose(step.candidate[1], 0.54, abs_tol=1e-9)
    assert step.cost < _quadratic_convex(z0)

    # Uji clamping di batas [0, 1]^2 dengan rate besar
    step_clamped = modul10_optimasi.gradient_descent_step((0.05, 0.95), _quadratic_convex, rate=5.0)
    assert 0.0 <= step_clamped.candidate[0] <= 1.0
    assert 0.0 <= step_clamped.candidate[1] <= 1.0


def test_newton_step_exact_quadratic_and_sylvester_fallback() -> None:
    """Newton 2x2 melompat ke minimum kuadratik cembung dalam 1 langkah dan fallback GD saat tidak definit positif."""
    # 1. Kuadratik cembung -> 1 langkah langsung ke (0.60, 0.30)
    z0 = (0.45, 0.42)
    c0 = _quadratic_convex(z0)
    step_cvx = modul10_optimasi.newton_step(z0, c0, _quadratic_convex, fallback_rate=0.05, max_step=0.20)
    assert step_cvx.accepted is True
    assert "newton (" in step_cvx.detail
    assert math.isclose(step_cvx.candidate[0], 0.60, abs_tol=1e-7)
    assert math.isclose(step_cvx.candidate[1], 0.30, abs_tol=1e-7)
    assert step_cvx.cost < 1e-12

    # 2. Cekung murni (H00 < 0, det > 0) -> gagal Sylvester, wajib fallback GD
    z_cc = (0.40, 0.40)
    step_cc = modul10_optimasi.newton_step(
        z_cc, _quadratic_concave(z_cc), _quadratic_concave, fallback_rate=0.05, max_step=0.20
    )
    assert "newton_fallback_gd" in step_cc.detail
    assert step_cc.accepted is True
    assert step_cc.cost <= _quadratic_concave(z_cc)

    # 3. Titik pelana (H00 > 0, det < 0) -> gagal Sylvester, wajib fallback GD
    z_sd = (0.40, 0.40)
    step_sd = modul10_optimasi.newton_step(
        z_sd, _quadratic_saddle(z_sd), _quadratic_saddle, fallback_rate=0.05, max_step=0.20
    )
    assert "newton_fallback_gd" in step_sd.detail
    assert 0.0 <= step_sd.candidate[0] <= 1.0
    assert 0.0 <= step_sd.candidate[1] <= 1.0

    # 4. Penolakan saat kandidat menaikkan biaya (uji fallback step overshoot)
    step_rej = modul10_optimasi.newton_step(
        (0.40, 0.40), -100.0, _quadratic_concave, fallback_rate=0.01, max_step=0.20
    )
    assert step_rej.accepted is False


def test_annealing_step_metropolis_and_bounds() -> None:
    """SA mengikuti jadwal T_k = T0 * gamma^(k-1), kriteria Metropolis, dan menyimpan biaya kandidat."""
    z0 = (0.50, 0.50)
    c0 = _quadratic_convex(z0)
    seed = 123
    rng_actual = random.Random(seed)
    rng_ref = random.Random(seed)

    step = modul10_optimasi.annealing_step(
        z0, c0, iteration=5, cost_fn=_quadratic_convex, rng=rng_actual, t0=0.70, gamma=0.94
    )

    # Hitung manual dengan salinan rng yang sama
    temp = 0.70 * (0.94 ** 4)
    rad = 0.16 + 0.35 * temp
    cand_ref = (
        max(0.0, min(1.0, z0[0] + rng_ref.uniform(-rad, rad))),
        max(0.0, min(1.0, z0[1] + rng_ref.uniform(-rad, rad))),
    )
    cand_cost_ref = _quadratic_convex(cand_ref)
    delta_ref = cand_cost_ref - c0
    if delta_ref <= 0.0:
        expected_accept = True
    else:
        expected_accept = rng_ref.random() < math.exp(-delta_ref / temp)

    assert math.isclose(step.candidate[0], cand_ref[0], abs_tol=1e-12)
    assert math.isclose(step.candidate[1], cand_ref[1], abs_tol=1e-12)
    assert math.isclose(step.cost, cand_cost_ref, abs_tol=1e-12)
    assert step.accepted is expected_accept
    assert 0.0 <= step.candidate[0] <= 1.0
    assert 0.0 <= step.candidate[1] <= 1.0

    # Pastikan pada suhu sangat rendah, langkah menaikkan biaya ditolak namun cost tetap tercatat
    rng_cold = random.Random(7)
    # Mulai tepat di minimum global (0.60, 0.30) sehingga hampir semua kandidat menaikkan biaya
    cold_step = modul10_optimasi.annealing_step(
        (0.60, 0.30), 0.0, iteration=200, cost_fn=_quadratic_convex, rng=rng_cold, t0=0.70, gamma=0.94
    )
    assert cold_step.cost > 0.0
    assert cold_step.accepted is False


def test_optimize_kick_comparison_matches_proposal() -> None:
    """Uji A vs B Modul 10: dari titik awal terhalang pagar/kiper (25 m/s, 17.5 deg, 22 rad/s),
    SA lolos ke zona Top Bins dengan biaya lebih rendah dari GD dan Newton."""
    res_gd = modul10_optimasi.optimize_kick(25.0, 17.5, 22.0, method="gd", max_iter=45, seed=42)
    res_nw = modul10_optimasi.optimize_kick(25.0, 17.5, 22.0, method="newton", max_iter=45, seed=42)
    res_sa = modul10_optimasi.optimize_kick(25.0, 17.5, 22.0, method="sa", max_iter=45, seed=42)

    # Semua solusi dalam domain legal
    for res in (res_gd, res_nw, res_sa):
        assert config.M10_THETA_BOUNDS[0] <= res.best_theta_deg <= config.M10_THETA_BOUNDS[1]
        assert config.M10_SPIN_BOUNDS[0] <= res.best_spin <= config.M10_SPIN_BOUNDS[1]
        assert len(res.history) == 45

    # SA mencapai biaya jauh lebih rendah, lolos pagar, dan masuk zona Top Bins
    assert res_sa.best_cost < res_gd.best_cost < res_nw.best_cost
    assert res_sa.best_cost < 0.35
    assert res_sa.wall_y > config.WALL_TOP_Y
    assert config.TOP_BINS_MIN_Y <= res_sa.goal_y <= config.GOAL_MAX_Y

    # Konsistensi angka acuan tabel proposal
    assert math.isclose(res_gd.best_cost, 0.806, abs_tol=0.01)
    assert math.isclose(res_nw.best_cost, 3.687, abs_tol=0.01)
    assert math.isclose(res_sa.best_cost, 0.279, abs_tol=0.01)
    assert res_sa.evals == 46
    assert res_gd.evals == 226
