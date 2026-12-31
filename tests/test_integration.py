"""Uji integrasi end-to-end 6 modul numerik melalui jembatan engine/simulation.py."""

import math
from pathlib import Path

import config
from engine import simulation
from solvers import modul7_pdb
from solvers.contracts import MonteCarloResult


def test_full_proposal_integration_scenario() -> None:
    """Alur lengkap skenario integrasi proposal: v0=26, theta=20 deg, spin=+15, dt=0.05, seed=1."""
    # 1. Pra-tendang — Modul 9 (Monte Carlo xG%)
    mc = simulation.compute_mc_xg(26.0, 20.0, 15.0, n_samples=1000, seed=1, dt=0.05)
    assert isinstance(mc, MonteCarloResult)
    assert math.isclose(mc.xg, 0.644, abs_tol=1e-12)
    assert math.isclose(mc.std_error, 0.01514, abs_tol=1e-4)
    assert mc.goals + mc.wall_hits + mc.misses == 1000

    # 2. Pra-tendang — Modul 10 (AI Coach SA)
    coach = simulation.suggest_ai_coach(26.0, 20.0, 15.0, method="SA", seed=42)
    assert coach.wall_y > config.WALL_TOP_Y
    assert config.TOP_BINS_MIN_Y <= coach.goal_y <= config.GOAL_MAX_Y
    assert len(coach.curve_pts) >= 5

    # 3. Lintasan & deteksi tumbukan — Modul 7 + Modul 3
    snap = simulation.compute_preview(26.0, 20.0, 15.0, dt=0.05, radar_seed=config.M8_SENSOR_SEED)
    kick_ref = modul7_pdb.simulate_kick(26.0, 20.0, 15.0, method="rk4", dt=0.05, root_method="secant")

    assert snap.rk4_wall_y is not None and snap.rk4_wall_y > config.WALL_TOP_Y
    assert snap.rk4_goal_y is not None and kick_ref.goal_y is not None
    assert math.isclose(snap.rk4_goal_y, kick_ref.goal_y, abs_tol=1e-6)
    assert math.isclose(snap.rk4_goal_y, 2.0744, abs_tol=5e-3)
    assert snap.sec_t is not None and math.isclose(snap.sec_t, 0.9317, abs_tol=5e-4)
    assert snap.sec_iters < snap.bis_iters
    assert snap.sec_res < config.M3_TOL_POS

    # Euler meleset melewati batas atas gawang (2.33 m) sementara RK4 masuk Top Bins
    assert snap.euler_goal_y is not None and snap.euler_goal_y > config.GOAL_MAX_Y
    assert snap.rk4_outcome == "GOL • TOP BINS"
    assert snap.euler_outcome != "GOL • TOP BINS"

    # 4. Telemetri kecepatan — Modul 6 (beda pusat jauh lebih teliti dari beda maju)
    assert snap.err_kmh_ctr < snap.err_kmh_fwd
    assert snap.err_kmh_ctr < 0.05
    assert snap.speed_kmh_goal > simulation.KEEPER_MAX_SAVE_KMH

    # 5. Kurva pratinjau Lagrange — Modul 8
    assert len(snap.lagrange_curve) == 65
    assert len(snap.radar_pts) == config.M8_SENSOR_COUNT


def test_keeper_ai_preset_linear_vs_quadratic_impact() -> None:
    """Skenario Kiper AI (25 m/s, 20 deg, 20 rad/s): Linear gagal, Orde 2 menepis bola."""
    v0, th, sp = config.M8_TEST_SHOT
    snap = simulation.compute_preview(v0, th, sp, dt=0.05, radar_seed=config.M8_SENSOR_SEED)

    assert snap.quad_rmse < snap.lin_rmse
    assert snap.quad_r2 > snap.lin_r2
    assert snap.lin_pred_y > 3.5  # Underfitting linear melambung di atas mistar
    assert config.GOAL_MIN_Y <= snap.quad_pred_y <= config.GOAL_MAX_Y

    outcome_linear = simulation.classify_outcome(
        snap.rk4_wall_y, snap.rk4_goal_y, snap.rk4_gk_y, snap.lin_pred_y, snap.speed_kmh_goal
    )
    outcome_quad = simulation.classify_outcome(
        snap.rk4_wall_y, snap.rk4_goal_y, snap.rk4_gk_y, snap.quad_pred_y, snap.speed_kmh_goal
    )
    assert "GOL" in outcome_linear
    assert outcome_quad == "DITEPIS KIPER"


def test_wall_hit_preset_and_coach_escape() -> None:
    """Skenario Kena Pagar (24 m/s, 15 deg, 10 rad/s): AI Coach SA meloloskan bola ke gawang."""
    snap = simulation.compute_preview(24.0, 15.0, 10.0, dt=0.05)
    assert snap.rk4_wall_y is not None and snap.rk4_wall_y <= config.WALL_TOP_Y
    assert snap.cross_x == config.WALL_X
    assert snap.rk4_outcome == "KENA PAGAR"

    coach_sa = simulation.suggest_ai_coach(24.0, 15.0, 10.0, method="SA", seed=42)
    assert coach_sa.wall_y > config.WALL_TOP_Y
    assert config.GOAL_MIN_Y <= coach_sa.goal_y <= config.GOAL_MAX_Y


def test_temporary_preview_data_removed() -> None:
    """Pastikan modul prototipe sementara sudah dihapus dan digantikan engine/simulation.py."""
    engine_dir = Path(__file__).resolve().parent.parent / "engine"
    assert not (engine_dir / "preview_data.py").exists()
    assert (engine_dir / "simulation.py").exists()


def test_sound_assets_and_headless_manager() -> None:
    """Pastikan seluruh 11 aset SFX WAV tersedia valid dan SoundManager aman saat mute/headless."""
    import wave

    from engine import audio

    paths = audio.ensure_sound_assets()
    assert len(paths) == 11
    for p in paths:
        assert p.exists() and p.stat().st_size > 1000
        with wave.open(str(p), "rb") as wf:
            assert wf.getnchannels() == 1
            assert wf.getsampwidth() == 2
            assert wf.getframerate() == audio.SAMPLE_RATE
            assert wf.getnframes() > 500

    mgr = audio.SoundManager(enabled=False)
    assert mgr.enabled is False
    mgr.play("kick")  # Tidak melempar error saat mute/headless


def test_bundled_ttf_font_assets_present() -> None:
    """Pastikan keempat berkas font .ttf open-source tersedia di assets/fonts/."""
    fonts_dir = Path(__file__).resolve().parent.parent / "assets" / "fonts"
    for filename in (
        "Roboto-Regular.ttf",
        "Roboto-Medium.ttf",
        "DejaVuSansMono.ttf",
        "DejaVuSansMono-Bold.ttf",
    ):
        fpath = fonts_dir / filename
        assert fpath.exists() and fpath.stat().st_size > 100_000


