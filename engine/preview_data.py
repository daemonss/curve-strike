"""Helper perhitungan fisika & simulasi lengkap untuk prototipe UI (`feat/ui-prototype`).

CATATAN: File ini tidak mengubah folder `solvers/` agar tidak bentrok dengan
branch `feat/physics-core`, `feat/keeper-telemetry`, dan `feat/xg-coach`.
Setelah seluruh modul solver selesai di-merge ke `main`, engine akan langsung
mengimpor `solvers.*`.
"""

from __future__ import annotations

import math
import random
import time
from dataclasses import dataclass

import numpy as np

import config

State = tuple[float, float, float, float]

KEEPER_REACH_M = 0.36
KEEPER_MAX_SAVE_KMH = 67.5  # Laju > 67,5 km/jam menembus tepisan kiper (Modul 6)


@dataclass
class CoachSuggestion:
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


@dataclass
class MCSnapshot:
    n_samples: int
    seed: int
    xg: float
    se: float
    goals: int
    wall_hits: int
    misses: int
    goal_ys: list[float]
    elapsed_ms: float


def _deriv(st: State, s: float) -> State:
    _, _, vx, vy = st
    spd = math.hypot(vx, vy)
    ax = -config.KD * spd * vx + config.KM * s * vy
    ay = -config.GRAVITY - config.KD * spd * vy - config.KM * s * vx
    return (vx, vy, ax, ay)


def _euler_step(st: State, h: float, s: float) -> State:
    d = _deriv(st, s)
    return (st[0] + h * d[0], st[1] + h * d[1], st[2] + h * d[2], st[3] + h * d[3])


def _rk4_step(st: State, h: float, s: float) -> State:
    k1 = _deriv(st, s)
    k2 = _deriv((st[0] + 0.5 * h * k1[0], st[1] + 0.5 * h * k1[1], st[2] + 0.5 * h * k1[2], st[3] + 0.5 * h * k1[3]), s)
    k3 = _deriv((st[0] + 0.5 * h * k2[0], st[1] + 0.5 * h * k2[1], st[2] + 0.5 * h * k2[2], st[3] + 0.5 * h * k2[3]), s)
    k4 = _deriv((st[0] + h * k3[0], st[1] + h * k3[1], st[2] + h * k3[2], st[3] + h * k3[3]), s)
    return (
        st[0] + (h / 6.0) * (k1[0] + 2.0 * k2[0] + 2.0 * k3[0] + k4[0]),
        st[1] + (h / 6.0) * (k1[1] + 2.0 * k2[1] + 2.0 * k3[1] + k4[1]),
        st[2] + (h / 6.0) * (k1[2] + 2.0 * k2[2] + 2.0 * k3[2] + k4[2]),
        st[3] + (h / 6.0) * (k1[3] + 2.0 * k2[3] + 2.0 * k3[3] + k4[3]),
    )


def _bisection(f, a: float, b: float, tol_t: float = config.M3_TOL_TIME) -> tuple[float, int, float]:
    fa = f(a)
    c = 0.5 * (a + b)
    for it in range(1, config.M3_MAX_ITER + 1):
        c = 0.5 * (a + b)
        fc = f(c)
        if 0.5 * (b - a) < tol_t:
            return c, it, abs(fc)
        if fa * fc < 0.0:
            b = c
        else:
            a, fa = c, fc
    return c, config.M3_MAX_ITER, abs(f(c))


def _secant(f, x0: float, x1: float, dt: float, tol_t: float = config.M3_TOL_TIME, tol_f: float = config.M3_TOL_POS) -> tuple[float, int, float]:
    f0, f1 = f(x0), f(x1)
    for it in range(1, config.M3_MAX_ITER + 1):
        denom = f1 - f0
        if abs(denom) < 1e-14:
            return x1, it, abs(f1)
        x2 = max(0.0, min(dt, x1 - f1 * (x1 - x0) / denom))
        f2 = f(x2)
        if abs(f2) < tol_f and abs(x2 - x1) < tol_t:
            return x2, it, abs(f2)
        x0, f0, x1, f1 = x1, f1, x2, f2
    return x1, config.M3_MAX_ITER, abs(f1)


def _newton_root(f, df, x0: float, dt: float, tol_t: float = config.M3_TOL_TIME, tol_f: float = config.M3_TOL_POS) -> tuple[float, int, float]:
    x = x0
    for it in range(1, config.M3_MAX_ITER + 1):
        fx = f(x)
        dfx = df(x)
        if abs(dfx) < 1e-12:
            return x, it, abs(fx)
        xn = max(0.0, min(dt, x - fx / dfx))
        fxn = f(xn)
        if abs(fxn) < tol_f and abs(xn - x) < tol_t:
            return xn, it, abs(fxn)
        x = xn
    return x, config.M3_MAX_ITER, abs(f(x))


def _lagrange(xs: list[float], ys: list[float], x_t: float) -> float:
    n = len(xs)
    total = 0.0
    for i in range(n):
        basis = 1.0
        for j in range(n):
            if i != j:
                basis *= (x_t - xs[j]) / (xs[i] - xs[j])
        total += ys[i] * basis
    return total


def _lin_ols(xs: list[float], ys: list[float]) -> tuple[tuple[float, float], float, float]:
    n = len(xs)
    sx = sum(xs)
    sy = sum(ys)
    sxy = sum(x * y for x, y in zip(xs, ys))
    sx2 = sum(x * x for x in xs)
    denom = n * sx2 - sx * sx
    b = (n * sxy - sx * sy) / (denom if abs(denom) > 1e-12 else 1e-12)
    a = (sy - b * sx) / n
    ybar = sy / n
    sse = sum((y - (a + b * x)) ** 2 for x, y in zip(xs, ys))
    sst = sum((y - ybar) ** 2 for y in ys) or 1e-12
    return (a, b), math.sqrt(sse / n), 1.0 - sse / sst


def _quad_ols(xs: list[float], ys: list[float]) -> tuple[tuple[float, float, float], float, float]:
    n = len(xs)
    sp = [sum(x**p for x in xs) for p in range(5)]
    sy = [sum((x**p) * y for x, y in zip(xs, ys)) for p in range(3)]
    m = [
        [float(sp[0]), sp[1], sp[2], sy[0]],
        [sp[1], sp[2], sp[3], sy[1]],
        [sp[2], sp[3], sp[4], sy[2]],
    ]
    for col in range(3):
        piv = max(range(col, 3), key=lambda r: abs(m[r][col]))
        m[col], m[piv] = m[piv], m[col]
        p = m[col][col] or 1e-12
        for row in range(col + 1, 3):
            fac = m[row][col] / p
            for k in range(col, 4):
                m[row][k] -= fac * m[col][k]
    a = [0.0, 0.0, 0.0]
    for row in range(2, -1, -1):
        a[row] = (m[row][3] - sum(m[row][k] * a[k] for k in range(row + 1, 3))) / m[row][row]
    ybar = sum(ys) / n
    sse = sum((y - (a[0] + a[1] * x + a[2] * x * x)) ** 2 for x, y in zip(xs, ys))
    sst = sum((y - ybar) ** 2 for y in ys) or 1e-12
    return (a[0], a[1], a[2]), math.sqrt(sse / n), 1.0 - sse / sst


def _run_trajectory(v0: float, theta_deg: float, spin: float, dt: float, step_fn) -> tuple[list[float], list[State]]:
    th = math.radians(theta_deg)
    st: State = (config.KICK_X, config.KICK_Y, v0 * math.cos(th), v0 * math.sin(th))
    times = [0.0]
    states = [st]
    t = 0.0
    max_steps = int(config.MAX_FLIGHT_TIME / dt)
    for _ in range(max_steps):
        nxt = step_fn(st, dt, spin)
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
    # Cek tepisan kiper AI (Modul 8 + batas kecepatan Modul 6)
    gk_clamped = max(0.35, min(2.45, gk_pred_y))
    if (
        gk_y_ball is not None
        and abs(gk_y_ball - gk_clamped) <= KEEPER_REACH_M
        and shot_speed_kmh <= KEEPER_MAX_SAVE_KMH
        and abs(gk_pred_y - gk_clamped) < 0.8  # bila prediksi ekstrem (>3.25m) kiper salah lompat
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
    e_times, e_states = _run_trajectory(v0, theta_deg, spin, dt, _euler_step)
    r_times, r_states = _run_trajectory(v0, theta_deg, spin, dt, _rk4_step)

    euler_wall_t, euler_wall_y = _interp_at_x(e_times, e_states, config.WALL_X)
    euler_goal_t, euler_goal_y = _interp_at_x(e_times, e_states, config.GOAL_X)
    _, euler_gk_y = _interp_at_x(e_times, e_states, config.GOALKEEPER_X)

    rk4_wall_t, rk4_wall_y = _interp_at_x(r_times, r_states, config.WALL_X)
    _, rk4_gk_y = _interp_at_x(r_times, r_states, config.GOALKEEPER_X)

    euler_pts = [(s[0], s[1]) for s in e_states if s[0] <= config.GOAL_X + 0.6 and s[1] >= 0.0]
    rk4_pts = [(s[0], s[1]) for s in r_states if s[0] <= config.GOAL_X + 0.6 and s[1] >= 0.0]

    # Interpolasi Lagrange pada 5 titik jangkar eksak (Modul 8)
    valid_rk = [s for s in r_states if s[0] <= config.GOAL_X + 0.3 and s[1] >= 0.0]
    if len(valid_rk) >= 5:
        idxs = [int(round(i * (len(valid_rk) - 1) / 4)) for i in range(5)]
        ax = [valid_rk[i][0] for i in idxs]
        ay = [valid_rk[i][1] for i in idxs]
        x_end = ax[-1]
        lagrange_curve = [(x_end * k / 64.0, _lagrange(ax, ay, x_end * k / 64.0)) for k in range(65)]
    else:
        lagrange_curve = rk4_pts

    # Zero-crossing Modul 3: pilih bidang pagar bila menabrak pagar, selain itu garis gawang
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
            f_c = lambda tau, st0=s0, xt=cross_x: _rk4_step(st0, tau, spin)[0] - xt
            df_c = lambda tau, st0=s0: _rk4_step(st0, tau, spin)[2]
            tb, bis_it, bis_res = _bisection(f_c, 0.0, dt)
            ts, sec_it, sec_res = _secant(f_c, 0.0, dt, dt)
            tn, newt_it, newt_res = _newton_root(f_c, df_c, 0.5 * dt, dt)
            bis_t = r_times[i] + tb
            sec_t = r_times[i] + ts
            newt_t = r_times[i] + tn
            s_hit = _rk4_step(s0, ts, spin)
            cross_y = s_hit[1]
            if not hit_wall_rk4:
                rk4_goal_t = sec_t
                rk4_goal_y = cross_y
            else:
                rk4_wall_t = sec_t
                rk4_wall_y = cross_y
            break

    # Modul 6: turunan numerik beda maju vs beda pusat pada i_mid (t = 0.50 s)
    i_mid = min(10, max(1, len(r_states) - 2))
    vx_true, vy_true = r_states[i_mid][2], r_states[i_mid][3]
    speed_kmh_true = 3.6 * math.hypot(vx_true, vy_true)
    vx_f = (r_states[i_mid + 1][0] - r_states[i_mid][0]) / dt
    vy_f = (r_states[i_mid + 1][1] - r_states[i_mid][1]) / dt
    vx_c = (r_states[i_mid + 1][0] - r_states[i_mid - 1][0]) / (2.0 * dt)
    vy_c = (r_states[i_mid + 1][1] - r_states[i_mid - 1][1]) / (2.0 * dt)
    speed_kmh_fwd = 3.6 * math.hypot(vx_f, vy_f)
    speed_kmh_ctr = 3.6 * math.hypot(vx_c, vy_c)
    err_kmh_fwd = abs(speed_kmh_fwd - speed_kmh_true)
    err_kmh_ctr = abs(speed_kmh_ctr - speed_kmh_true)

    # Beda mundur di garis gawang (atau titik akhir)
    ig = max(1, next((i for i, s in enumerate(r_states) if s[0] >= config.GOAL_X), len(r_states) - 1))
    vx_g = (r_states[ig][0] - r_states[ig - 1][0]) / dt
    vy_g = (r_states[ig][1] - r_states[ig - 1][1]) / dt
    speed_kmh_goal = 3.6 * math.hypot(vx_g, vy_g)
    angle_deg_goal = math.degrees(math.atan2(vy_g, vx_g))

    # Modul 8: 10 sampel radar awal berderau
    rng = random.Random(radar_seed)
    n_obs = min(config.M8_SENSOR_COUNT, len(r_states))
    radar_pts = [(r_states[i][0], r_states[i][1] + rng.gauss(0.0, config.M8_SENSOR_NOISE)) for i in range(n_obs)]
    rxs = [p[0] for p in radar_pts]
    rys = [p[1] for p in radar_pts]
    lin_c, lin_rmse, lin_r2 = _lin_ols(rxs, rys)
    quad_c, quad_rmse, quad_r2 = _quad_ols(rxs, rys)
    lin_pred_y = lin_c[0] + lin_c[1] * config.GOAL_X
    quad_pred_y = quad_c[0] + quad_c[1] * config.GOAL_X + quad_c[2] * (config.GOAL_X ** 2)

    rk4_outcome = classify_outcome(rk4_wall_y, rk4_goal_y, rk4_gk_y, quad_pred_y, speed_kmh_goal)
    euler_outcome = classify_outcome(euler_wall_y, euler_goal_y, euler_gk_y, quad_pred_y, speed_kmh_goal)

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
        lin_pred_y=lin_pred_y,
        quad_pred_y=quad_pred_y,
        lin_r2=lin_r2,
        quad_r2=quad_r2,
        lin_rmse=lin_rmse,
        quad_rmse=quad_rmse,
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
) -> MCSnapshot:
    t0 = time.perf_counter()
    rng = np.random.default_rng(seed)
    v0a = rng.normal(v0, config.M9_SIGMA_V0, size=n_samples)
    tha = np.radians(rng.normal(theta_deg, config.M9_SIGMA_THETA_DEG, size=n_samples))
    sa = rng.normal(spin, config.M9_SIGMA_SPIN, size=n_samples)

    st = np.column_stack([
        np.full(n_samples, config.KICK_X),
        np.full(n_samples, config.KICK_Y),
        v0a * np.cos(tha),
        v0a * np.sin(tha),
    ])
    active = np.ones(n_samples, dtype=bool)
    hit_wall = np.zeros(n_samples, dtype=bool)
    goals = np.zeros(n_samples, dtype=bool)
    goal_ys = np.full(n_samples, np.nan)

    def drv(u: np.ndarray) -> np.ndarray:
        spd = np.hypot(u[:, 2], u[:, 3])
        return np.column_stack([
            u[:, 2],
            u[:, 3],
            -config.KD * spd * u[:, 2] + config.KM * sa * u[:, 3],
            -config.GRAVITY - config.KD * spd * u[:, 3] - config.KM * sa * u[:, 2],
        ])

    max_steps = int(config.MAX_FLIGHT_TIME / dt)
    for _ in range(max_steps):
        if not active.any():
            break
        k1 = drv(st)
        k2 = drv(st + 0.5 * dt * k1)
        k3 = drv(st + 0.5 * dt * k2)
        k4 = drv(st + dt * k3)
        nxt = st + (dt / 6.0) * (k1 + 2.0 * k2 + 2.0 * k3 + k4)

        cw = active & (st[:, 0] <= config.WALL_X) & (nxt[:, 0] >= config.WALL_X)
        if cw.any():
            f = (config.WALL_X - st[cw, 0]) / (nxt[cw, 0] - st[cw, 0])
            yw = st[cw, 1] + f * (nxt[cw, 1] - st[cw, 1])
            blk = yw <= config.WALL_TOP_Y
            idx = np.where(cw)[0][blk]
            hit_wall[idx] = True
            active[idx] = False

        cg = active & (nxt[:, 0] >= config.GOAL_X)
        if cg.any():
            f = (config.GOAL_X - st[cg, 0]) / (nxt[cg, 0] - st[cg, 0])
            yg = st[cg, 1] + f * (nxt[cg, 1] - st[cg, 1])
            idx = np.where(cg)[0]
            goal_ys[idx] = yg
            goals[idx] = (yg >= config.GOAL_MIN_Y) & (yg <= config.GOAL_MAX_Y)
            active[idx] = False

        active &= nxt[:, 1] >= 0.0
        st = np.where(active[:, None], nxt, st)

    g_cnt = int(goals.sum())
    w_cnt = int(hit_wall.sum())
    m_cnt = n_samples - g_cnt - w_cnt
    xg = g_cnt / n_samples
    se = math.sqrt(xg * (1.0 - xg) / n_samples)
    ys_valid = [float(y) for y in goal_ys[np.isfinite(goal_ys)] if 0.0 <= y <= 3.1]
    elapsed_ms = (time.perf_counter() - t0) * 1000.0
    return MCSnapshot(
        n_samples=n_samples,
        seed=seed,
        xg=xg,
        se=se,
        goals=g_cnt,
        wall_hits=w_cnt,
        misses=m_cnt,
        goal_ys=ys_valid,
        elapsed_ms=elapsed_ms,
    )


def suggest_ai_coach(
    v0: float,
    start_theta: float,
    start_spin: float,
    method: str = "SA",
    seed: int = 42,
) -> CoachSuggestion:
    """Optimasi 2D nyata: GD, Newton (Sylvester + fallback GD), dan Simulated Annealing."""
    t0 = time.perf_counter()
    eval_count = [0]

    def eval_kick(th_deg: float, s: float) -> tuple[float, float]:
        th = math.radians(th_deg)
        st: State = (0.0, config.KICK_Y, v0 * math.cos(th), v0 * math.sin(th))
        yw = yg = None
        for _ in range(72):
            nxt = _rk4_step(st, 0.05, s)
            if yw is None and st[0] <= config.WALL_X <= nxt[0]:
                f = (config.WALL_X - st[0]) / (nxt[0] - st[0])
                yw = st[1] + f * (nxt[1] - st[1])
            if nxt[0] >= config.GOAL_X:
                f = (config.GOAL_X - st[0]) / (nxt[0] - st[0])
                yg = st[1] + f * (nxt[1] - st[1])
                break
            st = nxt
            if st[1] < -2.0:
                break
        return (yw if yw is not None else -1.0), (yg if yg is not None else -1.5)

    def cost_z(z: tuple[float, float]) -> float:
        eval_count[0] += 1
        th = 10.0 + z[0] * 28.0
        s = -30.0 + z[1] * 60.0
        yw, yg = eval_kick(th, s)
        beta = 6.0
        d_wall = config.WALL_TOP_Y - yw
        sp_w = (math.log1p(math.exp(beta * d_wall)) if beta * d_wall < 30.0 else beta * d_wall) / beta
        pen_wall = 10.0 * (sp_w ** 2)
        pen_gk = 3.2 * math.exp(-((yg - config.GOALKEEPER_INIT_Y) ** 2) / (2.0 * 0.40 ** 2))
        d_bar = yg - config.GOAL_MAX_Y
        sp_b = (math.log1p(math.exp(beta * d_bar)) if beta * d_bar < 30.0 else beta * d_bar) / beta
        pen_bar = 8.0 * (sp_b ** 2)
        return 1.2 * ((yg - config.M10_TARGET_Y) ** 2) + pen_wall + pen_gk + pen_bar + 0.08 * ((s / 30.0) ** 2)

    z = [
        max(0.0, min(1.0, (start_theta - 10.0) / 28.0)),
        max(0.0, min(1.0, (start_spin + 30.0) / 60.0)),
    ]
    cur = cost_z((z[0], z[1]))
    best_z = z[:]
    best_c = cur
    h = 0.01
    rng = random.Random(seed)

    for k in range(1, 46):
        if method == "GD":
            g0 = (cost_z((min(1.0, z[0] + h), z[1])) - cost_z((max(0.0, z[0] - h), z[1]))) / (2.0 * h)
            g1 = (cost_z((z[0], min(1.0, z[1] + h))) - cost_z((z[0], max(0.0, z[1] - h)))) / (2.0 * h)
            s0 = max(-0.06, min(0.06, 0.008 * g0))
            s1 = max(-0.06, min(0.06, 0.008 * g1))
            nz = [max(0.0, min(1.0, z[0] - s0)), max(0.0, min(1.0, z[1] - s1))]
            z, cur = nz, cost_z((nz[0], nz[1]))
        elif method == "Newt":
            f00 = cur
            fp0 = cost_z((min(1.0, z[0] + h), z[1]))
            fm0 = cost_z((max(0.0, z[0] - h), z[1]))
            f0p = cost_z((z[0], min(1.0, z[1] + h)))
            f0m = cost_z((z[0], max(0.0, z[1] - h)))
            fpp = cost_z((min(1.0, z[0] + h), min(1.0, z[1] + h)))
            fpm = cost_z((min(1.0, z[0] + h), max(0.0, z[1] - h)))
            fmp = cost_z((max(0.0, z[0] - h), min(1.0, z[1] + h)))
            fmm = cost_z((max(0.0, z[0] - h), max(0.0, z[1] - h)))
            g0 = (fp0 - fm0) / (2.0 * h)
            g1 = (f0p - f0m) / (2.0 * h)
            h00 = (fp0 - 2.0 * f00 + fm0) / (h * h)
            h11 = (f0p - 2.0 * f00 + f0m) / (h * h)
            h01 = (fpp - fpm - fmp + fmm) / (4.0 * h * h)
            det = h00 * h11 - h01 * h01
            if h00 > 1e-6 and det > 1e-6:
                d0 = max(-0.10, min(0.10, (h11 * g0 - h01 * g1) / det))
                d1 = max(-0.10, min(0.10, (-h01 * g0 + h00 * g1) / det))
            else:
                d0 = max(-0.06, min(0.06, 0.008 * g0))
                d1 = max(-0.06, min(0.06, 0.008 * g1))
            nz = [max(0.0, min(1.0, z[0] - d0)), max(0.0, min(1.0, z[1] - d1))]
            nc = cost_z((nz[0], nz[1]))
            if nc <= cur:
                z, cur = nz, nc
        else:  # SA
            temp = config.M10_SA_T0 * (config.M10_SA_GAMMA ** (k - 1))
            rad = 0.16 + 0.35 * temp
            nz = [
                max(0.0, min(1.0, z[0] + rng.uniform(-rad, rad))),
                max(0.0, min(1.0, z[1] + rng.uniform(-rad, rad))),
            ]
            nc = cost_z((nz[0], nz[1]))
            dj = nc - cur
            if dj <= 0.0 or rng.random() < math.exp(-dj / max(temp, 1e-6)):
                z, cur = nz, nc

        if cur < best_c:
            best_z, best_c = z[:], cur

    th_opt = round(10.0 + best_z[0] * 28.0, 1)
    s_opt = round(-30.0 + best_z[1] * 60.0, 1)
    yw, yg = eval_kick(th_opt, s_opt)
    _, st_curve = _run_trajectory(v0, th_opt, s_opt, 0.05, _rk4_step)
    curve_pts = [(st[0], st[1]) for st in st_curve if st[0] <= config.GOAL_X + 0.4 and st[1] >= 0.0]

    return CoachSuggestion(
        method=method,
        theta_deg=th_opt,
        spin=s_opt,
        cost=best_c,
        evals=eval_count[0],
        wall_y=yw,
        goal_y=yg,
        curve_pts=curve_pts,
        elapsed_ms=(time.perf_counter() - t0) * 1000.0,
    )
