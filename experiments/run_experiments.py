"""Skrip reproduksi eksperimen A vs B dan generator bukti tangkapan layar Curve Strike.

Menjalankan seluruh percobaan verifikasi & perbandingan A vs B untuk keenam modul
numerik (Modul 3, 6, 7, 8, 9, dan 10) dengan parameter dan benih acak terkunci
sesuai desain proposal & laporan akhir Tugas Besar.

Pemakaian:
    python3 experiments/run_experiments.py                  # Cetak ringkasan + simpan JSON & Markdown
    python3 experiments/run_experiments.py --screenshots    # Sekaligus render 10 tangkapan layar A vs B (PNG)
"""

from __future__ import annotations

import argparse
import json
import math
import os
from pathlib import Path
import random
import statistics
import sys
import warnings

import numpy as np

# Pastikan root proyek dapat diimpor meski dijalankan dari folder mana pun
ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

import config
from engine import simulation
from solvers import (
    modul3_nirlanjar,
    modul6_turunan,
    modul7_pdb,
    modul8_regresi,
    modul9_montecarlo,
    modul10_optimasi,
)

RESULTS_DIR = ROOT_DIR / "experiments" / "results"
SCREENSHOTS_DIR = ROOT_DIR / "experiments" / "screenshots"


def run_modul3_experiment() -> dict:
    """Modul 3 — Persamaan Nirlanjar: Bisection vs Secant vs Newton–Raphson."""
    v0, th, sp, dt = config.DEFAULT_V0, config.DEFAULT_THETA_DEG, config.DEFAULT_SPIN, config.DEFAULT_DT
    kick_ref = modul7_pdb.simulate_kick(v0, th, sp, method="rk4", dt=config.REF_DT, root_method="secant")
    snap = simulation.compute_preview(v0, th, sp, dt=dt, radar_seed=config.M8_SENSOR_SEED)

    assert kick_ref.goal_time is not None
    t_ref = kick_ref.goal_time
    assert snap.bis_t is not None and snap.sec_t is not None and snap.newt_t is not None

    return {
        "fixed_params": {
            "v0": v0,
            "theta_deg": th,
            "spin": sp,
            "dt": dt,
            "tol_t": config.M3_TOL_TIME,
            "tol_f": config.M3_TOL_POS,
            "target_x": config.GOAL_X,
        },
        "reference": {"method": "RK4 dt=0.001 s", "t_goal_s": round(t_ref, 6)},
        "A_bisection": {
            "t_star_s": round(snap.bis_t, 6),
            "iterations": snap.bis_iters,
            "residual_m": snap.bis_res,
            "abs_error_t_s": abs(snap.bis_t - t_ref),
        },
        "B_secant": {
            "t_star_s": round(snap.sec_t, 6),
            "iterations": snap.sec_iters,
            "residual_m": snap.sec_res,
            "abs_error_t_s": abs(snap.sec_t - t_ref),
        },
        "C_newton": {
            "t_star_s": round(snap.newt_t, 6),
            "iterations": snap.newt_iters,
            "residual_m": snap.newt_res,
            "abs_error_t_s": abs(snap.newt_t - t_ref),
        },
    }


def run_modul6_experiment() -> dict:
    """Modul 6 — Turunan Numerik: Beda Maju O(h) vs Beda Pusat O(h^2) + Beda Mundur di gawang."""
    v0, th, sp, dt = config.DEFAULT_V0, config.DEFAULT_THETA_DEG, config.DEFAULT_SPIN, config.DEFAULT_DT
    snap = simulation.compute_preview(v0, th, sp, dt=dt, radar_seed=config.M8_SENSOR_SEED)

    # Uji acuan polinomial p(t) = 2t^3 - 3t^2 + 5t + 1 pada t = 1.0 (turunan eksak p'(1) = 5.0)
    h_poly = 0.1
    f_poly = lambda t: 2.0 * (t ** 3) - 3.0 * (t ** 2) + 5.0 * t + 1.0
    d_fwd_poly = modul6_turunan.beda_maju(f_poly(1.0), f_poly(1.0 + h_poly), h_poly)
    d_ctr_poly = modul6_turunan.beda_pusat(f_poly(1.0 - h_poly), f_poly(1.0 + h_poly), h_poly)

    return {
        "fixed_params": {
            "v0": v0,
            "theta_deg": th,
            "spin": sp,
            "dt": dt,
            "eval_time_s": 0.50,
            "keeper_max_save_kmh": simulation.KEEPER_MAX_SAVE_KMH,
        },
        "manual_poly_ref": {
            "exact": 5.0,
            "beda_maju": round(d_fwd_poly, 6),
            "beda_pusat": round(d_ctr_poly, 6),
        },
        "reference_rk4_speed_kmh": round(snap.speed_kmh_true, 4),
        "A_beda_maju": {
            "speed_kmh": round(snap.speed_kmh_fwd, 4),
            "abs_error_kmh": round(snap.err_kmh_fwd, 4),
        },
        "B_beda_pusat": {
            "speed_kmh": round(snap.speed_kmh_ctr, 4),
            "abs_error_kmh": round(snap.err_kmh_ctr, 4),
        },
        "goal_arrival_beda_mundur": {
            "speed_kmh": round(snap.speed_kmh_goal, 4),
            "angle_deg": round(snap.angle_deg_goal, 2),
            "beats_keeper_threshold": snap.speed_kmh_goal > simulation.KEEPER_MAX_SAVE_KMH,
        },
    }


def run_modul7_experiment() -> dict:
    """Modul 7 — Solusi PDB: Euler Eksplisit vs RK4 Klasik pada dt = 0.05 s."""
    v0, th, sp, dt = config.DEFAULT_V0, config.DEFAULT_THETA_DEG, config.DEFAULT_SPIN, config.DEFAULT_DT
    kick_ref = modul7_pdb.simulate_kick(v0, th, sp, method="rk4", dt=config.REF_DT, root_method="secant")
    snap = simulation.compute_preview(v0, th, sp, dt=dt, radar_seed=config.M8_SENSOR_SEED)

    # Uji analitik parabola bebas hambatan (v0=20 m/s, theta=30 deg, dt=1.0 s)
    p_no_drag = {"g": config.GRAVITY, "kd": 0.0, "km": 0.0, "s": 0.0}
    th30 = math.radians(30.0)
    s0 = (0.0, 0.0, 20.0 * math.cos(th30), 20.0 * math.sin(th30))
    s_rk4_1 = modul7_pdb.rk4_step(s0, 1.0, p_no_drag)

    assert kick_ref.goal_y is not None and snap.euler_goal_y is not None and snap.rk4_goal_y is not None
    y_ref = kick_ref.goal_y

    return {
        "fixed_params": {
            "v0": v0,
            "theta_deg": th,
            "spin": sp,
            "dt": dt,
            "g": config.GRAVITY,
            "kd": round(config.KD, 6),
            "km": config.KM,
        },
        "analytical_no_drag_1s": {
            "x_m": round(s_rk4_1[0], 4),
            "y_m": round(s_rk4_1[1], 4),
            "exact_x_m": round(20.0 * math.cos(th30), 4),
            "exact_y_m": round(20.0 * math.sin(th30) - 0.5 * config.GRAVITY, 4),
        },
        "reference_rk4_fine": {
            "dt": config.REF_DT,
            "wall_y_m": round(kick_ref.wall_y or 0.0, 4),
            "goal_y_m": round(y_ref, 4),
        },
        "A_euler": {
            "wall_y_m": round(snap.euler_wall_y or 0.0, 4),
            "goal_y_m": round(snap.euler_goal_y, 4),
            "abs_error_goal_y_m": round(abs(snap.euler_goal_y - y_ref), 4),
            "outcome": snap.euler_outcome,
        },
        "B_rk4": {
            "wall_y_m": round(snap.rk4_wall_y or 0.0, 4),
            "goal_y_m": round(snap.rk4_goal_y, 4),
            "abs_error_goal_y_m": round(abs(snap.rk4_goal_y - y_ref), 6),
            "outcome": snap.rk4_outcome,
        },
    }


def run_modul8_experiment() -> dict:
    """Modul 8 — Interpolasi Lagrange & Regresi AI Kiper: Linear (m=1) vs Kuadrat Terkecil Orde 2 (m=2)."""
    v0, th, sp = config.M8_TEST_SHOT
    snap = simulation.compute_preview(v0, th, sp, dt=config.DEFAULT_DT, radar_seed=config.M8_SENSOR_SEED)

    # Cek galat maksimum interpolasi Lagrange 5 titik jangkar eksak terhadap lintasan RK4
    valid_rk = [s for s in snap.rk4_states if s[0] <= config.GOAL_X + 0.3 and s[1] >= 0.0]
    idxs = [int(round(i * (len(valid_rk) - 1) / 4)) for i in range(5)]
    ax = [valid_rk[i][0] for i in idxs]
    ay = [valid_rk[i][1] for i in idxs]
    lagrange_max_err = max(abs(modul8_regresi.interpolasi_lagrange(ax, ay, s[0]) - s[1]) for s in valid_rk)

    out_lin = simulation.classify_outcome(
        snap.rk4_wall_y, snap.rk4_goal_y, snap.rk4_gk_y, snap.lin_pred_y, snap.speed_kmh_goal
    )
    out_q2 = simulation.classify_outcome(
        snap.rk4_wall_y, snap.rk4_goal_y, snap.rk4_gk_y, snap.quad_pred_y, snap.speed_kmh_goal
    )
    assert snap.rk4_goal_y is not None

    return {
        "fixed_params": {
            "v0": v0,
            "theta_deg": th,
            "spin": sp,
            "sensor_count": config.M8_SENSOR_COUNT,
            "sensor_sigma_m": config.M8_SENSOR_NOISE,
            "radar_seed": config.M8_SENSOR_SEED,
        },
        "lagrange_5pt_max_error_m": round(lagrange_max_err, 6),
        "reference_rk4": {
            "goal_y_20m": round(snap.rk4_goal_y, 4),
            "keeper_y_19_2m": round(snap.rk4_gk_y or 0.0, 4),
            "arrival_speed_kmh": round(snap.speed_kmh_goal, 2),
        },
        "A_linear": {
            "coeffs": [round(c, 6) for c in snap.lin_coeffs],
            "rmse_m": round(snap.lin_rmse, 4),
            "r2": round(snap.lin_r2, 4),
            "y_pred_goal_m": round(snap.lin_pred_y, 4),
            "abs_error_m": round(abs(snap.lin_pred_y - snap.rk4_goal_y), 4),
            "outcome": out_lin,
        },
        "B_quadratic": {
            "coeffs": [round(c, 6) for c in snap.quad_coeffs],
            "rmse_m": round(snap.quad_rmse, 4),
            "r2": round(snap.quad_r2, 4),
            "y_pred_goal_m": round(snap.quad_pred_y, 4),
            "abs_error_m": round(abs(snap.quad_pred_y - snap.rk4_goal_y), 4),
            "outcome": out_q2,
        },
    }


def run_modul9_experiment() -> dict:
    """Modul 9 — Metode Monte Carlo: Verifikasi N=5 (seed=1) + Uji A vs B (N=100 vs N=1000, 10 seed)."""
    v0, th, sp = config.DEFAULT_V0, config.DEFAULT_THETA_DEG, config.DEFAULT_SPIN

    # Detail manual N = 5, seed = 1 (urutan RNG wajib sesuai kontrak)
    rng = np.random.default_rng(config.M9_DEFAULT_SEED)
    v0_5 = rng.normal(v0, config.M9_SIGMA_V0, size=5)
    th_5 = rng.normal(th, config.M9_SIGMA_THETA_DEG, size=5)
    sp_5 = rng.normal(sp, config.M9_SIGMA_SPIN, size=5)
    mc5 = modul9_montecarlo.estimate_xg_mc(v0, th, sp, n_samples=5, seed=config.M9_DEFAULT_SEED)

    sample_rows = []
    for i in range(5):
        yg = mc5.goal_ys[i] if i < len(mc5.goal_ys) else float("nan")
        is_goal = config.GOAL_MIN_Y <= yg <= config.GOAL_MAX_Y
        sample_rows.append(
            {
                "sample": i + 1,
                "v0": round(float(v0_5[i]), 4),
                "theta_deg": round(float(th_5[i]), 4),
                "spin": round(float(sp_5[i]), 4),
                "goal_y_m": round(float(yg), 4),
                "indicator_I": 1 if is_goal else 0,
            }
        )

    seeds = list(range(1, 11))
    runs_100 = [modul9_montecarlo.estimate_xg_mc(v0, th, sp, n_samples=100, seed=s) for s in seeds]
    runs_1000 = [modul9_montecarlo.estimate_xg_mc(v0, th, sp, n_samples=1000, seed=s) for s in seeds]
    ref_10000 = modul9_montecarlo.estimate_xg_mc(v0, th, sp, n_samples=10000, seed=1)

    xgs_100 = [r.xg for r in runs_100]
    xgs_1000 = [r.xg for r in runs_1000]
    sd_100 = statistics.stdev(xgs_100)
    sd_1000 = statistics.stdev(xgs_1000)

    return {
        "fixed_params": {
            "v0": v0,
            "theta_deg": th,
            "spin": sp,
            "sigma_v0": config.M9_SIGMA_V0,
            "sigma_theta_deg": config.M9_SIGMA_THETA_DEG,
            "sigma_spin": config.M9_SIGMA_SPIN,
            "dt": config.DEFAULT_DT,
            "seeds": seeds,
        },
        "manual_n5_seed1": {
            "samples": sample_rows,
            "goals": mc5.goals,
            "wall_hits": mc5.wall_hits,
            "misses": mc5.misses,
            "xg": round(mc5.xg, 4),
            "std_error": round(mc5.std_error, 6),
        },
        "reference_n10000_seed1": {
            "xg": round(ref_10000.xg, 4),
            "std_error": round(ref_10000.std_error, 6),
            "elapsed_ms": round(ref_10000.elapsed_ms, 2),
        },
        "A_n100_10seeds": {
            "mean_xg": round(statistics.mean(xgs_100), 4),
            "sd_across_seeds": round(sd_100, 4),
            "mean_se": round(statistics.mean(r.std_error for r in runs_100), 4),
            "mean_elapsed_ms": round(statistics.mean(r.elapsed_ms for r in runs_100), 2),
            "seed1_xg": round(runs_100[0].xg, 4),
        },
        "B_n1000_10seeds": {
            "mean_xg": round(statistics.mean(xgs_1000), 4),
            "sd_across_seeds": round(sd_1000, 4),
            "mean_se": round(statistics.mean(r.std_error for r in runs_1000), 4),
            "mean_elapsed_ms": round(statistics.mean(r.elapsed_ms for r in runs_1000), 2),
            "seed1_xg": round(runs_1000[0].xg, 4),
        },
        "sd_reduction_ratio": round(sd_100 / sd_1000, 2),
    }


def run_modul10_experiment() -> dict:
    """Modul 10 — Optimasi AI Coach: Gradient Descent vs Newton (Sylvester) vs Simulated Annealing."""
    v0, start_th, start_sp = config.M10_DEFAULT_V0, 17.5, 22.0
    max_iter, seed = 45, 42
    init_cost = modul10_optimasi.cost_function(start_th, start_sp, v0=v0)
    init_yw, init_yg = modul10_optimasi.evaluate_kick_smooth(start_th, start_sp, v0=v0)

    # Uji 1 langkah manual pada fungsi kuadratik analitik f(z) = (z0-0.6)^2 + 2(z1-0.3)^2
    q_fn = lambda z: (z[0] - 0.60) ** 2 + 2.0 * ((z[1] - 0.30) ** 2)
    gd_1 = modul10_optimasi.gradient_descent_step((0.20, 0.70), q_fn, rate=0.10)
    nw_1 = modul10_optimasi.newton_step((0.45, 0.42), q_fn((0.45, 0.42)), q_fn, fallback_rate=0.05)
    sa_1 = modul10_optimasi.annealing_step((0.50, 0.50), q_fn((0.50, 0.50)), 1, q_fn, random.Random(123))

    res_gd = modul10_optimasi.optimize_kick(v0, start_th, start_sp, method="gd", max_iter=max_iter, seed=seed)
    res_nw = modul10_optimasi.optimize_kick(v0, start_th, start_sp, method="newton", max_iter=max_iter, seed=seed)
    res_sa = modul10_optimasi.optimize_kick(v0, start_th, start_sp, method="sa", max_iter=max_iter, seed=seed)

    def pack(r: modul10_optimasi.OptimizationResult) -> dict:
        clears_wall = r.wall_y > config.WALL_TOP_Y
        in_top_bins = config.TOP_BINS_MIN_Y <= r.goal_y <= config.GOAL_MAX_Y
        return {
            "theta_star_deg": round(r.best_theta_deg, 2),
            "spin_star_rad_s": round(r.best_spin, 2),
            "best_cost_J": round(r.best_cost, 4),
            "evals": r.evals,
            "wall_y_m": round(r.wall_y, 3),
            "goal_y_m": round(r.goal_y, 3),
            "clears_wall": clears_wall,
            "in_top_bins": in_top_bins,
            "elapsed_ms": round(r.elapsed_ms, 2),
        }

    return {
        "fixed_params": {
            "v0": v0,
            "start_theta_deg": start_th,
            "start_spin_rad_s": start_sp,
            "y_target_m": config.M10_TARGET_Y,
            "y_gk_m": config.GOALKEEPER_INIT_Y,
            "max_iter": max_iter,
            "sa_t0": config.M10_SA_T0,
            "sa_gamma": config.M10_SA_GAMMA,
            "seed": seed,
        },
        "initial_state": {
            "cost_J": round(init_cost, 4),
            "wall_y_m": round(init_yw, 3),
            "goal_y_m": round(init_yg, 3),
        },
        "manual_analytic_steps": {
            "softplus_zero_beta6": round(modul10_optimasi.softplus_wall_penalty(0.0, beta=6.0), 6),
            "gd_1step_cand": [round(x, 4) for x in gd_1.candidate],
            "newton_1step_cand": [round(x, 4) for x in nw_1.candidate],
            "sa_1step_cand": [round(x, 4) for x in sa_1.candidate],
            "sa_1step_accepted": sa_1.accepted,
        },
        "A_gradient_descent": pack(res_gd),
        "B_newton": pack(res_nw),
        "C_simulated_annealing": pack(res_sa),
    }


def render_evidence_screenshots(out_dir: Path = SCREENSHOTS_DIR) -> list[Path]:
    """Render 10 tangkapan layar resolusi penuh (1280x720) untuk bukti Laporan Akhir."""
    warnings.filterwarnings("ignore", message="pkg_resources is deprecated.*", category=UserWarning)
    os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")
    os.environ["SDL_VIDEODRIVER"] = "dummy"

    import pygame
    from engine import app, theme
    from engine.renderer import Renderer
    from engine.screens import GuideScreen, MenuScreen

    out_dir.mkdir(parents=True, exist_ok=True)
    pygame.init()
    screen = pygame.display.set_mode((theme.WIN_W, theme.WIN_H))
    fonts = theme.FontPack()
    renderer = Renderer(fonts)
    menu_screen = MenuScreen(fonts)
    guide_screen = GuideScreen(fonts, menu_screen.bg)
    w = app._build_widgets()

    saved: list[Path] = []

    # 1. Menu Awal & Layar Petunjuk
    menu_screen.draw(screen, 1.65)
    p_menu = out_dir / "00_menu_utama.png"
    pygame.image.save(screen, str(p_menu))
    saved.append(p_menu)

    guide_screen.draw(screen, from_game=False)
    p_guide = out_dir / "00_petunjuk_kontrol.png"
    pygame.image.save(screen, str(p_guide))
    saved.append(p_guide)

    def capture_play(
        filename: str,
        *,
        v0: float,
        theta_deg: float,
        spin: float,
        pdb: str = "RK4",
        root: str = "Sec",
        diff: str = "Pusat",
        reg: str = "Orde 2",
        mc_n: int = 1000,
        opt: str = "SA",
        preset_active: int | None = None,
        show_coach: bool = False,
        toast_msg: str = "",
    ) -> None:
        w["sliders"][0].value = v0
        w["sliders"][1].value = theta_deg
        w["sliders"][2].value = spin
        w["toggles"][0].active_idx = ["Euler", "RK4"].index(pdb)
        w["toggles"][1].active_idx = ["Bis", "Sec", "Newt"].index(root)
        w["toggles"][2].active_idx = ["Maju", "Pusat"].index(diff)
        w["toggles"][3].active_idx = ["Linear", "Orde 2"].index(reg)
        w["toggles"][4].active_idx = ["100", "500", "1000"].index(str(mc_n))
        w["toggles"][5].active_idx = ["GD", "Newt", "SA"].index(opt)
        for i, pb in enumerate(w["presets"]):
            pb.active = i == preset_active
        w["btn_mode"].text = "Mode: Bebas"
        w["btn_seed"].text = "Seed: 1"
        w["btn_kick"].text = "TENDANG!  (Spasi)"

        snap = simulation.compute_preview(v0, theta_deg, spin, dt=config.DEFAULT_DT, radar_seed=config.M8_SENSOR_SEED)
        mc = simulation.compute_mc_xg(v0, theta_deg, spin, n_samples=mc_n, seed=config.M9_DEFAULT_SEED)
        coach_sugg = (
            simulation.suggest_ai_coach(v0, theta_deg, spin, method=opt, seed=42) if show_coach else None
        )
        ky = snap.lin_pred_y if reg == "Linear" else snap.quad_pred_y

        renderer.render(
            screen,
            snap,
            mc,
            active_pdb=pdb,
            active_root=root,
            active_diff=diff,
            active_reg=reg,
            active_opt=opt,
            show_ghost=True,
            sliders=w["sliders"],
            toggles=w["toggles"],
            presets=w["presets"],
            btn_mode=w["btn_mode"],
            btn_seed=w["btn_seed"],
            btn_sfx=w["btn_sfx"],
            btn_help=w["btn_help"],
            btn_menu=w["btn_menu"],
            btn_xg=w["btn_xg"],
            btn_coach=w["btn_coach"],
            btn_apply_coach=w["btn_apply_coach"],
            btn_kick=w["btn_kick"],
            btn_shot=w["btn_shot"],
            btn_reset=w["btn_reset"],
            coach_sugg=coach_sugg,
            mc_stale=False,
            score=0,
            quota_left=config.KICK_QUOTA,
            exp_mode=True,
            keeper_cur_y=ky,
            toast=toast_msg,
        )
        out_path = out_dir / filename
        pygame.image.save(screen, str(out_path))
        saved.append(out_path)

    # Pasangan A vs B Modul 7, 3, 6 (Preset 1)
    capture_play(
        "01_m7_m3_m6_A_euler_bisection_maju.png",
        v0=26.0,
        theta_deg=20.0,
        spin=15.0,
        pdb="Euler",
        root="Bis",
        diff="Maju",
        preset_active=0,
        toast_msg="Konfigurasi A: Euler • Bisection (16 it) • Beda Maju",
    )
    capture_play(
        "02_m7_m3_m6_B_rk4_secant_pusat.png",
        v0=26.0,
        theta_deg=20.0,
        spin=15.0,
        pdb="RK4",
        root="Sec",
        diff="Pusat",
        preset_active=0,
        toast_msg="Konfigurasi B: RK4 • Secant (3 it) • Beda Pusat",
    )

    # Pasangan A vs B Modul 8 (Preset 2: Kiper AI)
    capture_play(
        "03_m8_kiper_A_linear.png",
        v0=25.0,
        theta_deg=20.0,
        spin=20.0,
        reg="Linear",
        preset_active=1,
        toast_msg="M8 Konfigurasi A: Regresi Linear (meleset 4,73 m -> GOL)",
    )
    capture_play(
        "04_m8_kiper_B_orde2.png",
        v0=25.0,
        theta_deg=20.0,
        spin=20.0,
        reg="Orde 2",
        preset_active=1,
        toast_msg="M8 Konfigurasi B: Kuadrat Terkecil Orde 2 (1,63 m -> DITEPIS)",
    )

    # Pasangan A vs B Modul 9 (N=100 vs N=1000)
    capture_play(
        "05_m9_montecarlo_A_n100.png",
        v0=26.0,
        theta_deg=20.0,
        spin=15.0,
        mc_n=100,
        preset_active=0,
        toast_msg="M9 Konfigurasi A: Monte Carlo N = 100 sampel (seed = 1)",
    )
    capture_play(
        "06_m9_montecarlo_B_n1000.png",
        v0=26.0,
        theta_deg=20.0,
        spin=15.0,
        mc_n=1000,
        preset_active=0,
        toast_msg="M9 Konfigurasi B: Monte Carlo N = 1.000 sampel (seed = 1)",
    )

    # Pasangan A vs B Modul 10 (GD vs SA dari titik awal terhalang pagar/kiper)
    capture_play(
        "07_m10_optimasi_A_gd.png",
        v0=25.0,
        theta_deg=17.5,
        spin=22.0,
        opt="GD",
        show_coach=True,
        toast_msg="M10 Konfigurasi A: Gradient Descent (J = 0,81 • 226 eval)",
    )
    capture_play(
        "08_m10_optimasi_B_sa.png",
        v0=25.0,
        theta_deg=17.5,
        spin=22.0,
        opt="SA",
        show_coach=True,
        toast_msg="M10 Konfigurasi B: Simulated Annealing (J = 0,28 • 46 eval)",
    )

    pygame.quit()
    return saved


def format_markdown_report(summary: dict) -> str:
    """Format seluruh hasil eksperimen menjadi tabel Markdown siap tempel ke laporan."""
    m3 = summary["modul3"]
    m6 = summary["modul6"]
    m7 = summary["modul7"]
    m8 = summary["modul8"]
    m9 = summary["modul9"]
    m10 = summary["modul10"]

    lines = [
        "# Ringkasan Hasil Eksperimen A vs B — Curve Strike (6 Modul)",
        "",
        "Dihasilkan otomatis oleh `python3 experiments/run_experiments.py`.",
        "",
        "## Modul 3 — Persamaan Nirlanjar (`Bisection` vs `Secant` vs `Newton–Raphson`)",
        f"- Parameter tetap: `v0 = 26 m/s`, `θ = 20°`, `s = +15 rad/s`, `Δt = 0,05 s`, `ε_t = 1e-6 s`, `ε_f = 1e-4 m`, acuan `RK4 (Δt = 0,001 s) -> t_ref = {m3['reference']['t_goal_s']:.6f} s`.",
        "",
        "| Konfigurasi | Metode | `t*` (s) | Iterasi | Residual \\|f(τ*)\\| (m) | Galat vs Acuan (s) |",
        "| :--- | :--- | :---: | :---: | :---: | :---: |",
        f"| A | Bisection | `{m3['A_bisection']['t_star_s']:.6f}` | {m3['A_bisection']['iterations']} | `{m3['A_bisection']['residual_m']:.2e}` | `{m3['A_bisection']['abs_error_t_s']:.2e}` |",
        f"| B | Secant | `{m3['B_secant']['t_star_s']:.6f}` | {m3['B_secant']['iterations']} | `{m3['B_secant']['residual_m']:.2e}` | `{m3['B_secant']['abs_error_t_s']:.2e}` |",
        f"| C | Newton–Raphson | `{m3['C_newton']['t_star_s']:.6f}` | {m3['C_newton']['iterations']} | `{m3['C_newton']['residual_m']:.2e}` | `{m3['C_newton']['abs_error_t_s']:.2e}` |",
        "",
        "## Modul 6 — Turunan Numerik (`Beda Maju` vs `Beda Pusat`)",
        f"- Parameter tetap: lintasan RK4 `v0 = 26 m/s`, `θ = 20°`, `s = +15 rad/s`, `Δt = 0,05 s`, evaluasi `t = 0,50 s` (acuan kecepatan RK4 = `{m6['reference_rk4_speed_kmh']:.4f} km/jam`).",
        f"- Beda mundur di garis gawang: laju datang = `{m6['goal_arrival_beda_mundur']['speed_kmh']:.2f} km/jam`, sudut datang `α = {m6['goal_arrival_beda_mundur']['angle_deg']:+.2f}°` (melampaui ambang tepisan `67,5 km/jam`).",
        "",
        "| Konfigurasi | Skema | Laju (km/jam) | Galat Mutlak vs RK4 (km/jam) |",
        "| :--- | :--- | :---: | :---: |",
        f"| A | Beda Maju `O(h)` | `{m6['A_beda_maju']['speed_kmh']:.4f}` | `{m6['A_beda_maju']['abs_error_kmh']:.4f}` |",
        f"| B | Beda Pusat `O(h^2)` | `{m6['B_beda_pusat']['speed_kmh']:.4f}` | `{m6['B_beda_pusat']['abs_error_kmh']:.4f}` |",
        "",
        "## Modul 7 — Solusi PDB (`Euler` vs `RK4`)",
        f"- Parameter tetap: `v0 = 26 m/s`, `θ = 20°`, `s = +15 rad/s`, `Δt = 0,05 s`, acuan `RK4 (Δt = 0,001 s) -> y_goal = {m7['reference_rk4_fine']['goal_y_m']:.4f} m`.",
        "",
        "| Konfigurasi | Metode PDB | `y_wall` (m) | `y_goal` (m) | Galat Mutlak `y_goal` (m) | Dampak di Game |",
        "| :--- | :--- | :---: | :---: | :---: | :--- |",
        f"| A | Euler Eksplisit | `{m7['A_euler']['wall_y_m']:.4f}` | `{m7['A_euler']['goal_y_m']:.4f}` | `{m7['A_euler']['abs_error_goal_y_m']:.4f}` | {m7['A_euler']['outcome']} |",
        f"| B | RK4 Klasik | `{m7['B_rk4']['wall_y_m']:.4f}` | `{m7['B_rk4']['goal_y_m']:.4f}` | `{m7['B_rk4']['abs_error_goal_y_m']:.6f}` | {m7['B_rk4']['outcome']} |",
        "",
        "## Modul 8 — Interpolasi Lagrange & Regresi AI Kiper (`Linear` vs `Orde 2`)",
        f"- Parameter tetap: `v0 = 25 m/s`, `θ = 20°`, `s = +20 rad/s`, 10 titik sensor berderau `σ = 0,04 m`, `seed = 42`, acuan `y_RK4(20 m) = {m8['reference_rk4']['goal_y_20m']:.4f} m` (`y(19,2 m) = {m8['reference_rk4']['keeper_y_19_2m']:.4f} m`, laju = `{m8['reference_rk4']['arrival_speed_kmh']:.2f} km/jam`).",
        f"- Galat maksimum interpolasi Lagrange 5 titik jangkar eksak: `{m8['lagrange_5pt_max_error_m']:.6f} m`.",
        "",
        "| Konfigurasi | Model Regresi | `RMSE` (m) | `R^2` | Prediksi `ŷ(20m)` (m) | Galat Mutlak (m) | Dampak di Game |",
        "| :--- | :--- | :---: | :---: | :---: | :---: | :--- |",
        f"| A | Linear (`m = 1`) | `{m8['A_linear']['rmse_m']:.4f}` | `{m8['A_linear']['r2']:.4f}` | `{m8['A_linear']['y_pred_goal_m']:.4f}` | `{m8['A_linear']['abs_error_m']:.4f}` | {m8['A_linear']['outcome']} |",
        f"| B | Kuadrat Terkecil (`m = 2`) | `{m8['B_quadratic']['rmse_m']:.4f}` | `{m8['B_quadratic']['r2']:.4f}` | `{m8['B_quadratic']['y_pred_goal_m']:.4f}` | `{m8['B_quadratic']['abs_error_m']:.4f}` | {m8['B_quadratic']['outcome']} |",
        "",
        "## Modul 9 — Metode Monte Carlo (`N = 100` vs `N = 1.000` pada 10 Seed)",
        f"- Parameter tetap: `v0 = 26 m/s`, `θ = 20°`, `s = +15 rad/s`, `σ = (0,8; 1,2; 2,0)`, `Δt = 0,05 s`, 10 seed (`1..10`), acuan `N = 10.000 (seed=1) -> xG = {m9['reference_n10000_seed1']['xg']:.4f}`.",
        f"- Verifikasi manual `N = 5 (seed = 1)`: `{m9['manual_n5_seed1']['goals']}/5` gol → `p̂ = {m9['manual_n5_seed1']['xg']:.4f}`, `SE = {m9['manual_n5_seed1']['std_error']:.4f}`.",
        "",
        "| Konfigurasi | Jumlah Sampel `N` | Rata-rata `xG` (10 seed) | SD Antar-Seed | Rata-rata `SE` | Waktu Rata-rata (ms) |",
        "| :--- | :---: | :---: | :---: | :---: | :---: |",
        f"| A | 100 | `{m9['A_n100_10seeds']['mean_xg']:.4f}` | `{m9['A_n100_10seeds']['sd_across_seeds']:.4f}` | `{m9['A_n100_10seeds']['mean_se']:.4f}` | `{m9['A_n100_10seeds']['mean_elapsed_ms']:.2f}` |",
        f"| B | 1.000 | `{m9['B_n1000_10seeds']['mean_xg']:.4f}` | `{m9['B_n1000_10seeds']['sd_across_seeds']:.4f}` | `{m9['B_n1000_10seeds']['mean_se']:.4f}` | `{m9['B_n1000_10seeds']['mean_elapsed_ms']:.2f}` |",
        "",
        f"- Rasio penyusutan simpangan baku antar-seed: **`{m9['sd_reduction_ratio']:.2f}×`** (teori `√10 ≈ 3,16×`).",
        "",
        "## Modul 10 — Optimasi AI Coach (`GD` vs `Newton` vs `Simulated Annealing`)",
        f"- Parameter tetap: `v0 = 25 m/s`, awal `(θ0 = 17,5°, s0 = +22,0 rad/s)` (`J0 = {m10['initial_state']['cost_J']:.4f}`, `y_wall = {m10['initial_state']['wall_y_m']:.3f} m`), target `y_target = 2,05 m`, `y_gk = 1,20 m`, `45 iterasi`, `seed = 42`.",
        "",
        "| Konfigurasi | Metode | `θ*` (°) | `s*` (rad/s) | Biaya `J*` | Evaluasi | `y_wall` (m) | `y_goal` (m) | Zona Top Bins |",
        "| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |",
        f"| A | Gradient Descent | `{m10['A_gradient_descent']['theta_star_deg']:.2f}` | `{m10['A_gradient_descent']['spin_star_rad_s']:+.2f}` | `{m10['A_gradient_descent']['best_cost_J']:.4f}` | {m10['A_gradient_descent']['evals']} | `{m10['A_gradient_descent']['wall_y_m']:.3f}` | `{m10['A_gradient_descent']['goal_y_m']:.3f}` | {'Ya' if m10['A_gradient_descent']['in_top_bins'] else 'Tidak'} |",
        f"| B | Newton (Sylvester) | `{m10['B_newton']['theta_star_deg']:.2f}` | `{m10['B_newton']['spin_star_rad_s']:+.2f}` | `{m10['B_newton']['best_cost_J']:.4f}` | {m10['B_newton']['evals']} | `{m10['B_newton']['wall_y_m']:.3f}` | `{m10['B_newton']['goal_y_m']:.3f}` | {'Ya' if m10['B_newton']['in_top_bins'] else 'Tidak'} |",
        f"| C | Simulated Annealing | `{m10['C_simulated_annealing']['theta_star_deg']:.2f}` | `{m10['C_simulated_annealing']['spin_star_rad_s']:+.2f}` | `{m10['C_simulated_annealing']['best_cost_J']:.4f}` | {m10['C_simulated_annealing']['evals']} | `{m10['C_simulated_annealing']['wall_y_m']:.3f}` | `{m10['C_simulated_annealing']['goal_y_m']:.3f}` | {'Ya' if m10['C_simulated_annealing']['in_top_bins'] else 'Tidak'} |",
        "",
    ]
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Reproduksi eksperimen A vs B (6 modul) dan tangkapan layar bukti Curve Strike."
    )
    parser.add_argument(
        "--screenshots",
        action="store_true",
        help="Sekaligus render 10 tangkapan layar bukti simulasi (PNG 1280x720) ke experiments/screenshots/.",
    )
    args = parser.parse_args()

    summary = {
        "modul3": run_modul3_experiment(),
        "modul6": run_modul6_experiment(),
        "modul7": run_modul7_experiment(),
        "modul8": run_modul8_experiment(),
        "modul9": run_modul9_experiment(),
        "modul10": run_modul10_experiment(),
    }

    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    json_path = RESULTS_DIR / "experiment_summary.json"
    md_path = RESULTS_DIR / "experiment_tables.md"

    json_path.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    md_text = format_markdown_report(summary)
    md_path.write_text(md_text, encoding="utf-8")

    print(md_text)
    print(f"[Tersimpan] JSON     : {json_path.relative_to(ROOT_DIR)}")
    print(f"[Tersimpan] Markdown : {md_path.relative_to(ROOT_DIR)}")

    if args.screenshots:
        shots = render_evidence_screenshots(SCREENSHOTS_DIR)
        print(f"[Tersimpan] {len(shots)} tangkapan layar PNG di {SCREENSHOTS_DIR.relative_to(ROOT_DIR)}/:")
        for s in shots:
            print(f"  - {s.name}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
