"""Modul 7 — Solusi Persamaan Diferensial Biasa (Euler eksplisit & RK4 klasik).

Penanggung jawab: Dimas Artha Harfianto (Physics Core)
"""

from __future__ import annotations

import math

import config
from solvers import modul3_nirlanjar
from solvers.contracts import KickResult, RootResult, State


def derivatives(state: State, params: dict[str, float]) -> State:
    """Hitung turunan (dx/dt, dy/dt, dvx/dt, dvy/dt) sebagai satu sumber fisika bersama."""
    _x, _y, vx, vy = state
    g = params["g"]
    kd = params["kd"]
    km = params["km"]
    s = params["s"]

    speed = math.hypot(vx, vy)
    dx_dt = vx
    dy_dt = vy
    dvx_dt = -kd * speed * vx + km * s * vy
    dvy_dt = -g - kd * speed * vy - km * s * vx
    return (dx_dt, dy_dt, dvx_dt, dvy_dt)


def euler_step(state: State, dt: float, params: dict[str, float]) -> State:
    """Satu langkah metode Euler eksplisit — O(dt)."""
    if dt == 0.0:
        return state

    d = derivatives(state, params)
    return (
        state[0] + dt * d[0],
        state[1] + dt * d[1],
        state[2] + dt * d[2],
        state[3] + dt * d[3],
    )


def rk4_step(state: State, dt: float, params: dict[str, float]) -> State:
    """Satu langkah metode Runge–Kutta orde 4 klasik — O(dt^4)."""
    if dt == 0.0:
        return state

    k1 = derivatives(state, params)

    s2 = tuple(state[i] + 0.5 * dt * k1[i] for i in range(4))
    k2 = derivatives(s2, params)  # type: ignore[arg-type]

    s3 = tuple(state[i] + 0.5 * dt * k2[i] for i in range(4))
    k3 = derivatives(s3, params)  # type: ignore[arg-type]

    s4 = tuple(state[i] + dt * k3[i] for i in range(4))
    k4 = derivatives(s4, params)  # type: ignore[arg-type]

    return (
        state[0] + (dt / 6.0) * (k1[0] + 2.0 * k2[0] + 2.0 * k3[0] + k4[0]),
        state[1] + (dt / 6.0) * (k1[1] + 2.0 * k2[1] + 2.0 * k3[1] + k4[1]),
        state[2] + (dt / 6.0) * (k1[2] + 2.0 * k2[2] + 2.0 * k3[2] + k4[2]),
        state[3] + (dt / 6.0) * (k1[3] + 2.0 * k2[3] + 2.0 * k3[3] + k4[3]),
    )


def _solve_crossing(
    state: State,
    dt: float,
    params: dict[str, float],
    axis: int,
    target: float,
    root_method: str,
) -> RootResult:
    """Cari offset waktu tau in [0, dt] saat state[axis] mencapai target."""

    def f(tau: float) -> float:
        return rk4_step(state, tau, params)[axis] - target

    def df(tau: float) -> float:
        # Turunan posisi terhadap waktu adalah komponen kecepatan (vx=state[2], vy=state[3])
        return rk4_step(state, tau, params)[axis + 2]

    if root_method == "bisection":
        return modul3_nirlanjar.bisection(
            f, 0.0, dt, tol_t=config.M3_TOL_TIME, max_iter=config.M3_MAX_ITER
        )
    if root_method == "newton":
        return modul3_nirlanjar.newton_raphson(
            f,
            df,
            0.5 * dt,
            tol_t=config.M3_TOL_TIME,
            tol_f=config.M3_TOL_POS,
            max_iter=config.M3_MAX_ITER,
            bounds=(0.0, dt),
        )
    return modul3_nirlanjar.secant(
        f,
        0.0,
        dt,
        tol_t=config.M3_TOL_TIME,
        tol_f=config.M3_TOL_POS,
        max_iter=config.M3_MAX_ITER,
        bounds=(0.0, dt),
    )


def simulate_kick(
    v0: float,
    theta_deg: float,
    spin: float,
    *,
    method: str = "rk4",
    dt: float = 0.05,
    root_method: str = "secant",
) -> KickResult:
    """Simulasikan satu tendangan bebas dari (0, r) hingga melewati gawang/pagar/tanah."""
    if method not in ("euler", "rk4"):
        raise ValueError(f"Metode PDB tidak dikenal: {method}")
    if root_method not in ("bisection", "secant", "newton"):
        raise ValueError(f"Metode akar tidak dikenal: {root_method}")

    theta = math.radians(theta_deg)
    params = {
        "g": config.GRAVITY,
        "kd": config.KD,
        "km": config.KM,
        "s": spin,
    }
    state: State = (
        config.KICK_X,
        config.KICK_Y,
        v0 * math.cos(theta),
        v0 * math.sin(theta),
    )
    step_fn = rk4_step if method == "rk4" else euler_step

    times = [0.0]
    states = [state]
    t = 0.0
    wall_time: float | None = None
    wall_y: float | None = None

    while t < config.MAX_FLIGHT_TIME:
        next_state = step_fn(state, dt, params)
        next_t = t + dt

        # 1. Cek melintasi bidang pagar betis (x = 9.15 m)
        if state[0] < config.WALL_X <= next_state[0] and wall_time is None:
            res_wall = _solve_crossing(state, dt, params, axis=0, target=config.WALL_X, root_method=root_method)
            hit_state = rk4_step(state, res_wall.tau, params)
            wall_time = t + res_wall.tau
            wall_y = hit_state[1]
            if wall_y <= config.WALL_TOP_Y:
                times.append(wall_time)
                states.append(hit_state)
                return KickResult(
                    times=times,
                    states=states,
                    outcome="wall",
                    wall_time=wall_time,
                    wall_y=wall_y,
                    crossing=res_wall,
                )

        # 2. Cek melintasi garis gawang (x = 20.0 m)
        if state[0] < config.GOAL_X <= next_state[0]:
            res_goal = _solve_crossing(state, dt, params, axis=0, target=config.GOAL_X, root_method=root_method)
            hit_state = rk4_step(state, res_goal.tau, params)
            goal_time = t + res_goal.tau
            goal_y = hit_state[1]
            times.append(goal_time)
            states.append(hit_state)
            outcome = "goal" if config.GOAL_MIN_Y <= goal_y <= config.GOAL_MAX_Y else "over"
            return KickResult(
                times=times,
                states=states,
                outcome=outcome,
                wall_time=wall_time,
                wall_y=wall_y,
                goal_time=goal_time,
                goal_y=goal_y,
                crossing=res_goal,
            )

        # 3. Cek menyentuh tanah (y = r = 0.11 m) saat bola sedang turun
        if t > 0.0 and state[1] > config.BALL_RADIUS >= next_state[1]:
            res_gnd = _solve_crossing(state, dt, params, axis=1, target=config.BALL_RADIUS, root_method=root_method)
            hit_state = rk4_step(state, res_gnd.tau, params)
            times.append(t + res_gnd.tau)
            states.append(hit_state)
            return KickResult(
                times=times,
                states=states,
                outcome="short",
                wall_time=wall_time,
                wall_y=wall_y,
                crossing=res_gnd,
            )

        state = next_state
        t = next_t
        times.append(t)
        states.append(state)

    return KickResult(times=times, states=states, outcome="ground", wall_time=wall_time, wall_y=wall_y)