"""Jembatan simulasi engine yang mengintegrasikan keenam solver numerik asli.

Seluruh perhitungan numerik didelegasikan langsung ke paket `solvers/`:
  - Modul 3 (`solvers.modul3_nirlanjar`): Bisection, Secant, Newton–Raphson
  - Modul 6 (`solvers.modul6_turunan`): beda maju, mundur, pusat, laju & sudut
  - Modul 7 (`solvers.modul7_pdb`): Euler eksplisit & RK4 klasik
  - Modul 8 (`solvers.modul8_regresi`): interpolasi Lagrange, OLS linear & orde 2
  - Modul 9 (`solvers.modul9_montecarlo`): Monte Carlo xG% ter-vektorisasi NumPy
  - Modul 10 (`solvers.modul10_optimasi`): AI Coach GD, Newton (Sylvester), SA
"""

from __future__ import annotations

from dataclasses import dataclass
import math
import random

import config
from solvers import (
    modul3_nirlanjar,
    modul6_turunan,
    modul7_pdb,
    modul8_regresi,
    modul9_montecarlo,
    modul10_optimasi,
)
from solvers.contracts import MonteCarloResult, State

KEEPER_REACH_M = 0.36
KEEPER_MAX_SAVE_KMH = 67.5  # Laju > 67,5 km/jam menembus tepisan kiper (Modul 6)

_COACH_METHOD_MAP = {
    "GD": "gd",
    "Newt": "newton",
    "SA": "sa",
    "gd": "gd",
    "newton": "newton",
    "sa": "sa",
}


@dataclass(frozen=True)
class CoachSuggestion:
    """Rekomendasi setelan (theta*, spin*) dari AI Coach (Modul 10) untuk UI."""

    method: str
    theta_deg: float
    spin: float
    cost: float
    evals: int
    wall_y: float
    goal_y: float
    curve_pts: list[tuple[float, float]]
    elapsed_ms: float


@dataclass
class PreviewSnapshot:
    """Snapshot penuh seluruh metrik numerik 6 modul untuk satu setelan tendangan."""

    v0: float
    theta_deg: float
    spin: float
    dt: float
    radar_seed: int
    euler_pts: list[tuple[float, float]]
    euler_states: list[State]
    euler_times: list[float]
    rk4_pts: list[tuple[float, float]]
    rk4_states: list[State]
    rk4_times: list[float]
    lagrange_curve: list[tuple[float, float]]
    euler_wall_y: float | None
    euler_wall_t: float | None
    euler_goal_y: float | None
    euler_goal_t: float | None
    rk4_wall_y: float | None
    rk4_wall_t: float | None
    rk4_goal_y: float | None
    rk4_goal_t: float | None
    rk4_outcome: str
    euler_outcome: str
    # Modul 3 roots (pada bidang tumbukan utama RK4)
    cross_x: float
    cross_y: float | None
    bis_t: float | None
    bis_iters: int
    bis_res: float
    sec_t: float | None
    sec_iters: int
    sec_res: float
    newt_t: float | None
    newt_iters: int
    newt_res: float
    # Modul 6 turunan numerik
    speed_kmh_true: float
    speed_kmh_fwd: float
    speed_kmh_ctr: float
    err_kmh_fwd: float
    err_kmh_ctr: float
    speed_kmh_goal: float
    angle_deg_goal: float
    # Modul 8 AI Kiper
    radar_pts: list[tuple[float, float]]
    lin_coeffs: tuple[float, float]
    quad_coeffs: tuple[float, float, float]
    lin_pred_y: float
    quad_pred_y: float
    lin_r2: float
    quad_r2: float
    lin_rmse: float
    quad_rmse: float
    rk4_gk_y: float | None
    euler_gk_y: float | None


def _physics_params(spin: float) -> dict[str, float]:
    return {
        "g": config.GRAVITY,
        "kd": config.KD,
        "km": config.KM,
        "s": spin,
    }


def _run_trajectory(
    v0: float,
    theta_deg: float,
    spin: float,
    dt: float,
    *,
    method: str = "rk4",
) -> tuple[list[float], list[State]]:
    """Integrasikan lintasan penuh untuk pratinjau memakai Modul 7 (`euler_step` / `rk4_step`)."""
    th = math.radians(theta_deg)
    params = _physics_params(spin)
    step_fn = modul7_pdb.rk4_step if method == "rk4" else modul7_pdb.euler_step

    st: State = (config.KICK_X, config.KICK_Y, v0 * math.cos(th), v0 * math.sin(th))
    times = [0.0]
    states = [st]
    t = 0.0
    max_steps = max(1, int(config.MAX_FLIGHT_TIME / dt))
    for _ in range(max_steps):
        nxt = step_fn(st, dt, params)
        t += dt
        times.append(t)
        states.append(nxt)
        st = nxt
        if st[0] >= config.GOAL_X + 1.2 or st[1] < -0.2:
            break
    return times, states


def _interp_at_x(times: list[float], states: list[State], x_target: float) -> tuple[float | None, float | None]:
    for i in range(len(states) - 1):
        s0, s1 = states[i], states[i + 1]
        if s0[0] <= x_target <= s1[0] and s1[0] != s0[0]:
            f = (x_target - s0[0]) / (s1[0] - s0[0])
            return times[i] + f * (times[i + 1] - times[i]), s0[1] + f * (s1[1] - s0[1])
    return None, None


def classify_outcome(
    wall_y: float | None,
    goal_y: float | None,
    gk_y_ball: float | None,
    gk_pred_y: float,
    shot_speed_kmh: float,
) -> str:
    """Klasifikasikan hasil tendangan berdasarkan posisi pagar, gawang, kiper AI, dan laju datang."""
    if wall_y is not None and wall_y <= config.WALL_TOP_Y:
        return "KENA PAGAR"
    if goal_y is None:
        return "JATUH PENDEK"
    if config.GOAL_MAX_Y < goal_y <= config.CROSSBAR_HEIGHT + config.BALL_RADIUS:
        return "KENA MISTAR"
    if goal_y > config.CROSSBAR_HEIGHT + config.BALL_RADIUS:
        return "DI ATAS MISTAR"
    if goal_y < config.GOAL_MIN_Y:
        return "MENYUSUR TANAH"

    # Cek tepisan kiper AI (prediksi Modul 8 + batas kekuatan tepisan dari laju Modul 6)
    gk_clamped = max(0.35, min(2.45, gk_pred_y))
    if (
        gk_y_ball is not None
        and abs(gk_y_ball - gk_clamped) <= KEEPER_REACH_M
        and shot_speed_kmh <= KEEPER_MAX_SAVE_KMH
        and abs(gk_pred_y - gk_clamped) < 0.8
    ):
        return "DITEPIS KIPER"
    if goal_y >= config.TOP_BINS_MIN_Y:
        return "GOL • TOP BINS"
    return "GOL"


def compute_preview(
    v0: float,
    theta_deg: float,
    spin: float,
    dt: float = config.DEFAULT_DT,
    radar_seed: int = config.M8_SENSOR_SEED,
) -> PreviewSnapshot:
    """Hitung snapshot penuh pratinjau memakai Modul 7, Modul 3, Modul 6, dan Modul 8 asli."""
    params = _physics_params(spin)

    # ── Modul 7: lintasan Euler vs RK4 ────────────────────────────────────────
    e_times, e_states = _run_trajectory(v0, theta_deg, spin, dt, method="euler")
    r_times, r_states = _run_trajectory(v0, theta_deg, spin, dt, method="rk4")

    euler_wall_t, euler_wall_y = _interp_at_x(e_times, e_states, config.WALL_X)
    euler_goal_t, euler_goal_y = _interp_at_x(e_times, e_states, config.GOAL_X)
    _, euler_gk_y = _interp_at_x(e_times, e_states, config.GOALKEEPER_X)

    rk4_wall_t, rk4_wall_y = _interp_at_x(r_times, r_states, config.WALL_X)
    _, rk4_gk_y = _interp_at_x(r_times, r_states, config.GOALKEEPER_X)

    euler_pts = [(s[0], s[1]) for s in e_states if s[0] <= config.GOAL_X + 0.6 and s[1] >= 0.0]
    rk4_pts = [(s[0], s[1]) for s in r_states if s[0] <= config.GOAL_X + 0.6 and s[1] >= 0.0]

    # ── Modul 8 (Bagian 1): Interpolasi Lagrange pada 5 titik jangkar eksak ──
    valid_rk = [s for s in r_states if s[0] <= config.GOAL_X + 0.3 and s[1] >= 0.0]
    if len(valid_rk) >= 5:
        idxs = [int(round(i * (len(valid_rk) - 1) / 4)) for i in range(5)]
        ax = [valid_rk[i][0] for i in idxs]
        ay = [valid_rk[i][1] for i in idxs]
        x_end = ax[-1]
        lagrange_curve = [
            (x_end * k / 64.0, modul8_regresi.interpolasi_lagrange(ax, ay, x_end * k / 64.0))
            for k in range(65)
        ]
    else:
        lagrange_curve = rk4_pts

    # ── Modul 3: Zero-crossing eksak (Bisection, Secant, Newton–Raphson) ─────
    hit_wall_rk4 = rk4_wall_y is not None and rk4_wall_y <= config.WALL_TOP_Y
    cross_x = config.WALL_X if hit_wall_rk4 else config.GOAL_X
    cross_y = None
    rk4_goal_t, rk4_goal_y = _interp_at_x(r_times, r_states, config.GOAL_X)
    bis_t = sec_t = newt_t = None
    bis_it = sec_it = newt_it = 0
    bis_res = sec_res = newt_res = 0.0

    for i in range(len(r_states) - 1):
        s0, s1 = r_states[i], r_states[i + 1]
        if s0[0] <= cross_x <= s1[0]:
            def f_c(tau: float, st0: State = s0, xt: float = cross_x) -> float:
                return modul7_pdb.rk4_step(st0, tau, params)[0] - xt

            def df_c(tau: float, st0: State = s0) -> float:
                return modul7_pdb.rk4_step(st0, tau, params)[2]

            res_bis = modul3_nirlanjar.bisection(
                f_c, 0.0, dt, tol_t=config.M3_TOL_TIME, max_iter=config.M3_MAX_ITER
            )
            res_sec = modul3_nirlanjar.secant(
                f_c,
                0.0,
                dt,
                tol_t=config.M3_TOL_TIME,
                tol_f=config.M3_TOL_POS,
                max_iter=config.M3_MAX_ITER,
                bounds=(0.0, dt),
            )
            res_newt = modul3_nirlanjar.newton_raphson(
                f_c,
                df_c,
                0.5 * dt,
                tol_t=config.M3_TOL_TIME,
                tol_f=config.M3_TOL_POS,
                max_iter=config.M3_MAX_ITER,
                bounds=(0.0, dt),
            )

            bis_t, bis_it, bis_res = r_times[i] + res_bis.tau, res_bis.iterations, res_bis.residual
            sec_t, sec_it, sec_res = r_times[i] + res_sec.tau, res_sec.iterations, res_sec.residual
            newt_t, newt_it, newt_res = r_times[i] + res_newt.tau, res_newt.iterations, res_newt.residual

            s_hit = modul7_pdb.rk4_step(s0, res_sec.tau, params)
            cross_y = s_hit[1]
            if not hit_wall_rk4:
                rk4_goal_t = sec_t
                rk4_goal_y = cross_y
            else:
                rk4_wall_t = sec_t
                rk4_wall_y = cross_y
            break

    # ── Modul 6: Turunan numerik (beda maju, beda pusat, beda mundur) ────────
    xs_all = [s[0] for s in r_states]
    ys_all = [s[1] for s in r_states]
    vel_fwd = modul6_turunan.compute_velocities(xs_all, ys_all, dt, interior_scheme="forward")
    vel_ctr = modul6_turunan.compute_velocities(xs_all, ys_all, dt, interior_scheme="central")

    i_mid = min(10, max(1, len(r_states) - 2))
    speed_kmh_true, _ = modul6_turunan.speed_and_angle(r_states[i_mid][2], r_states[i_mid][3])
    speed_kmh_fwd, _ = modul6_turunan.speed_and_angle(*vel_fwd[i_mid])
    speed_kmh_ctr, _ = modul6_turunan.speed_and_angle(*vel_ctr[i_mid])
    err_kmh_fwd = abs(speed_kmh_fwd - speed_kmh_true)
    err_kmh_ctr = abs(speed_kmh_ctr - speed_kmh_true)

    # Beda mundur di garis gawang (atau titik akhir lintasan)
    ig = max(1, next((i for i, s in enumerate(r_states) if s[0] >= config.GOAL_X), len(r_states) - 1))
    vx_g = modul6_turunan.beda_mundur(r_states[ig - 1][0], r_states[ig][0], dt)
    vy_g = modul6_turunan.beda_mundur(r_states[ig - 1][1], r_states[ig][1], dt)
    speed_kmh_goal, angle_rad_goal = modul6_turunan.speed_and_angle(vx_g, vy_g)
    angle_deg_goal = math.degrees(angle_rad_goal)

    # ── Modul 8 (Bagian 2): AI Kiper — Regresi Linear vs Kuadrat Terkecil Orde 2 ─
    rng = random.Random(radar_seed)
    n_obs = min(config.M8_SENSOR_COUNT, len(r_states))
    radar_pts = [
        (r_states[i][0], r_states[i][1] + rng.gauss(0.0, config.M8_SENSOR_NOISE))
        for i in range(n_obs)
    ]
    rxs = [p[0] for p in radar_pts]
    rys = [p[1] for p in radar_pts]

    lin_fit = modul8_regresi.evaluate_fit(rxs, rys, config.GOAL_X, degree=1)
    quad_fit = modul8_regresi.evaluate_fit(rxs, rys, config.GOAL_X, degree=2)

    lin_c = (lin_fit.coeffs[0], lin_fit.coeffs[1])
    quad_c = (quad_fit.coeffs[0], quad_fit.coeffs[1], quad_fit.coeffs[2])

    rk4_outcome = classify_outcome(rk4_wall_y, rk4_goal_y, rk4_gk_y, quad_fit.y_pred_goal, speed_kmh_goal)
    euler_outcome = classify_outcome(euler_wall_y, euler_goal_y, euler_gk_y, quad_fit.y_pred_goal, speed_kmh_goal)

    return PreviewSnapshot(
        v0=v0,
        theta_deg=theta_deg,
        spin=spin,
        dt=dt,
        radar_seed=radar_seed,
        euler_pts=euler_pts,
        euler_states=e_states,
        euler_times=e_times,
        rk4_pts=rk4_pts,
        rk4_states=r_states,
        rk4_times=r_times,
        lagrange_curve=lagrange_curve,
        euler_wall_y=euler_wall_y,
        euler_wall_t=euler_wall_t,
        euler_goal_y=euler_goal_y,
        euler_goal_t=euler_goal_t,
        rk4_wall_y=rk4_wall_y,
        rk4_wall_t=rk4_wall_t,
        rk4_goal_y=rk4_goal_y,
        rk4_goal_t=rk4_goal_t,
        rk4_outcome=rk4_outcome,
        euler_outcome=euler_outcome,
        cross_x=cross_x,
        cross_y=cross_y,
        bis_t=bis_t,
        bis_iters=bis_it,
        bis_res=bis_res,
        sec_t=sec_t,
        sec_iters=sec_it,
        sec_res=sec_res,
        newt_t=newt_t,
        newt_iters=newt_it,
        newt_res=newt_res,
        speed_kmh_true=speed_kmh_true,
        speed_kmh_fwd=speed_kmh_fwd,
        speed_kmh_ctr=speed_kmh_ctr,
        err_kmh_fwd=err_kmh_fwd,
        err_kmh_ctr=err_kmh_ctr,
        speed_kmh_goal=speed_kmh_goal,
        angle_deg_goal=angle_deg_goal,
        radar_pts=radar_pts,
        lin_coeffs=lin_c,
        quad_coeffs=quad_c,
        lin_pred_y=lin_fit.y_pred_goal,
        quad_pred_y=quad_fit.y_pred_goal,
        lin_r2=lin_fit.r2,
        quad_r2=quad_fit.r2,
        lin_rmse=lin_fit.rmse,
        quad_rmse=quad_fit.rmse,
        rk4_gk_y=rk4_gk_y,
        euler_gk_y=euler_gk_y,
    )


def compute_mc_xg(
    v0: float,
    theta_deg: float,
    spin: float,
    n_samples: int = 1000,
    seed: int = config.M9_DEFAULT_SEED,
    dt: float = config.DEFAULT_DT,
) -> MonteCarloResult:
    """Delegasikan estimasi xG% dan heatmap langsung ke Modul 9 (`estimate_xg_mc`)."""
    return modul9_montecarlo.estimate_xg_mc(
        v0,
        theta_deg,
        spin,
        n_samples=n_samples,
        seed=seed,
        sigma_v0=config.M9_SIGMA_V0,
        sigma_theta_deg=config.M9_SIGMA_THETA_DEG,
        sigma_spin=config.M9_SIGMA_SPIN,
        dt=dt,
    )


def suggest_ai_coach(
    v0: float,
    start_theta: float,
    start_spin: float,
    method: str = "SA",
    seed: int = 42,
    max_iter: int = 45,
) -> CoachSuggestion:
    """Delegasikan optimasi AI Coach langsung ke Modul 10 (`optimize_kick`)."""
    method_key = _COACH_METHOD_MAP.get(method, "sa")
    res = modul10_optimasi.optimize_kick(
        v0,
        start_theta,
        start_spin,
        method=method_key,
        max_iter=max_iter,
        seed=seed,
    )

    th_opt = round(res.best_theta_deg, 1)
    s_opt = round(res.best_spin, 1)
    yw, yg = modul10_optimasi.evaluate_kick_smooth(th_opt, s_opt, v0=v0)
    _, st_curve = _run_trajectory(v0, th_opt, s_opt, config.DEFAULT_DT, method="rk4")
    curve_pts = [(st[0], st[1]) for st in st_curve if st[0] <= config.GOAL_X + 0.4 and st[1] >= 0.0]

    return CoachSuggestion(
        method=method,
        theta_deg=th_opt,
        spin=s_opt,
        cost=res.best_cost,
        evals=res.evals,
        wall_y=yw,
        goal_y=yg,
        curve_pts=curve_pts,
        elapsed_ms=res.elapsed_ms,
    )
