"""Uji unit Modul 8 — Interpolasi Lagrange, Regresi Linear, & Kuadrat Terkecil Orde 2."""

import math
import random

import pytest

import config
from solvers import modul8_regresi


def _simulate_rk4_for_m8_shot(
    v0: float,
    theta_deg: float,
    spin: float,
    dt: float,
) -> tuple[list[tuple[float, float, float, float]], float]:
    """Bangkitkan state RK4 dan tinggi aktual di x = GOAL_X tanpa bergantung pada stub Modul 7."""
    params = {
        "g": config.GRAVITY,
        "kd": config.KD,
        "km": config.KM,
        "s": spin,
    }

    def deriv(st: tuple[float, float, float, float]) -> tuple[float, float, float, float]:
        _x, _y, vx, vy = st
        speed = math.hypot(vx, vy)
        return (
            vx,
            vy,
            -params["kd"] * speed * vx + params["km"] * params["s"] * vy,
            -params["g"] - params["kd"] * speed * vy - params["km"] * params["s"] * vx,
        )

    def rk4(st: tuple[float, float, float, float], step: float) -> tuple[float, float, float, float]:
        if step == 0.0:
            return st
        k1 = deriv(st)
        k2 = deriv(tuple(st[i] + 0.5 * step * k1[i] for i in range(4)))  # type: ignore[arg-type]
        k3 = deriv(tuple(st[i] + 0.5 * step * k2[i] for i in range(4)))  # type: ignore[arg-type]
        k4 = deriv(tuple(st[i] + step * k3[i] for i in range(4)))  # type: ignore[arg-type]
        return tuple(
            st[i] + (step / 6.0) * (k1[i] + 2.0 * k2[i] + 2.0 * k3[i] + k4[i])
            for i in range(4)
        )  # type: ignore[return-value]

    theta = math.radians(theta_deg)
    state = (config.KICK_X, config.KICK_Y, v0 * math.cos(theta), v0 * math.sin(theta))
    states = [state]
    y_goal = float("nan")

    for _ in range(int(config.MAX_FLIGHT_TIME / dt)):
        nxt = rk4(state, dt)
        if state[0] < config.GOAL_X <= nxt[0]:
            lo, hi = 0.0, dt
            for _ in range(40):
                mid = 0.5 * (lo + hi)
                if rk4(state, mid)[0] < config.GOAL_X:
                    lo = mid
                else:
                    hi = mid
            y_goal = rk4(state, 0.5 * (lo + hi))[1]
            states.append(nxt)
            break
        state = nxt
        states.append(state)

    return states, y_goal


def test_lagrange_and_ols_references() -> None:
    # 1. Interpolasi Lagrange pada 4 simpul kuadratik eksak
    def quad(x: float) -> float:
        return 0.11 + 0.42 * x - 0.018 * x**2

    anchors_x = [0.0, 6.0, 13.0, 20.0]
    anchors_y = [quad(x) for x in anchors_x]

    for x_node, y_node in zip(anchors_x, anchors_y):
        assert math.isclose(
            modul8_regresi.interpolasi_lagrange(anchors_x, anchors_y, x_node),
            y_node,
            abs_tol=1e-12,
        )

    for k in range(50):
        x_eval = 20.0 * k / 49.0
        assert math.isclose(
            modul8_regresi.interpolasi_lagrange(anchors_x, anchors_y, x_eval),
            quad(x_eval),
            abs_tol=1e-11,
        )

    # 2. Acuan proposal OLS 3x3: (0, 0.1), (2, 0.9), (4, 1.5), (6, 1.7)
    # a = (0.09, 0.495, -0.0375), R^2 ~ 0.99871
    xs_ref = [0.0, 2.0, 4.0, 6.0]
    ys_ref = [0.1, 0.9, 1.5, 1.7]
    a0, a1, a2 = modul8_regresi.kuadrat_terkecil_orde2(xs_ref, ys_ref)

    assert math.isclose(a0, 0.09, abs_tol=1e-12)
    assert math.isclose(a1, 0.495, abs_tol=1e-12)
    assert math.isclose(a2, -0.0375, abs_tol=1e-12)

    fit_ref = modul8_regresi.evaluate_fit(xs_ref, ys_ref, x_goal=6.0, degree=2)
    assert fit_ref.degree == 2
    assert math.isclose(fit_ref.rmse, math.sqrt(0.002 / 4.0), abs_tol=1e-12)
    assert math.isclose(fit_ref.r2, 0.9987096774193548, abs_tol=1e-10)
    assert math.isclose(fit_ref.y_pred_goal, 1.71, abs_tol=1e-12)


def test_regresi_linier_exact_and_fit() -> None:
    xs = [0.0, 2.0, 4.0, 6.0, 8.0]
    ys = [1.5 + 2.25 * x for x in xs]

    a, b = modul8_regresi.regresi_linier(xs, ys)
    assert math.isclose(a, 1.5, abs_tol=1e-12)
    assert math.isclose(b, 2.25, abs_tol=1e-12)

    fit = modul8_regresi.evaluate_fit(xs, ys, x_goal=10.0, degree=1)
    assert fit.degree == 1
    assert math.isclose(fit.rmse, 0.0, abs_tol=1e-12)
    assert math.isclose(fit.r2, 1.0, abs_tol=1e-12)
    assert math.isclose(fit.y_pred_goal, 24.0, abs_tol=1e-12)


def test_keeper_ai_noisy_radar_degree1_vs_degree2() -> None:
    v0, theta_deg, spin = config.M8_TEST_SHOT
    states, y_actual = _simulate_rk4_for_m8_shot(v0, theta_deg, spin, config.DEFAULT_DT)

    rng = random.Random(config.M8_SENSOR_SEED)
    sensor_x = [states[i][0] for i in range(config.M8_SENSOR_COUNT)]
    sensor_y = [
        states[i][1] + rng.gauss(0.0, config.M8_SENSOR_NOISE)
        for i in range(config.M8_SENSOR_COUNT)
    ]

    assert sensor_x[-1] <= 9.97
    assert math.isclose(y_actual, 1.246, abs_tol=0.01)

    fit_lin = modul8_regresi.evaluate_fit(sensor_x, sensor_y, config.GOAL_X, degree=1)
    fit_quad = modul8_regresi.evaluate_fit(sensor_x, sensor_y, config.GOAL_X, degree=2)

    # Angka acuan proposal pada seed=42, sigma=0.04, 10 titik sensor awal
    assert math.isclose(fit_lin.y_pred_goal, 4.731, abs_tol=0.01)
    assert math.isclose(fit_lin.rmse, 0.130, abs_tol=0.005)
    assert math.isclose(fit_quad.y_pred_goal, 1.635, abs_tol=0.01)
    assert math.isclose(fit_quad.rmse, 0.021, abs_tol=0.005)

    # Orde 2 mengungguli regresi linear baik pada RMSE maupun galat ekstrapolasi di x_goal
    assert fit_quad.rmse < fit_lin.rmse
    assert fit_quad.r2 > fit_lin.r2
    assert abs(fit_quad.y_pred_goal - y_actual) < abs(fit_lin.y_pred_goal - y_actual)


def test_gauss_partial_pivoting_and_shifted_quadratic() -> None:
    # Uji partial pivoting langsung dengan entri diagonal 0 pada kolom pertama
    sol = modul8_regresi._solve_linear_gauss(
        [[0.0, 2.0, 1.0], [1.0, -1.0, 1.0], [2.0, 1.0, -1.0]],
        [7.0, 2.0, 1.0],
    )
    assert math.isclose(sol[0], 1.0, abs_tol=1e-12)
    assert math.isclose(sol[1], 2.0, abs_tol=1e-12)
    assert math.isclose(sol[2], 3.0, abs_tol=1e-12)

    # Uji pencocokan kuadratik pada titik tergeser dan tak berurutan
    xs = [13.0, 10.0, 12.0, 11.0]
    ys = [2.0 - 0.5 * x + 0.1 * x**2 for x in xs]
    a0, a1, a2 = modul8_regresi.kuadrat_terkecil_orde2(xs, ys)
    assert math.isclose(a0, 2.0, abs_tol=1e-10)
    assert math.isclose(a1, -0.5, abs_tol=1e-10)
    assert math.isclose(a2, 0.1, abs_tol=1e-10)


def test_modul8_input_validation_and_edge_cases() -> None:
    # Lagrange 1 titik
    assert modul8_regresi.interpolasi_lagrange([2.0], [5.5], 10.0) == 5.5

    # Data y konstan tidak memicu pembagian nol pada R^2
    fit_const = modul8_regresi.evaluate_fit([0.0, 1.0, 2.0, 3.0], [1.2, 1.2, 1.2, 1.2], 5.0, degree=2)
    assert math.isclose(fit_const.rmse, 0.0, abs_tol=1e-12)
    assert math.isclose(fit_const.r2, 1.0, abs_tol=1e-12)
    assert math.isclose(fit_const.y_pred_goal, 1.2, abs_tol=1e-12)

    # Panjang berbeda / kurang titik
    with pytest.raises(ValueError):
        modul8_regresi.interpolasi_lagrange([0.0, 1.0], [0.0], 0.5)
    with pytest.raises(ValueError):
        modul8_regresi.interpolasi_lagrange([], [], 0.5)
    with pytest.raises(ValueError):
        modul8_regresi.interpolasi_lagrange([1.0, 1.0], [2.0, 3.0], 1.5)

    with pytest.raises(ValueError):
        modul8_regresi.regresi_linier([1.0], [2.0])
    with pytest.raises(ValueError):
        modul8_regresi.regresi_linier([0.3, 0.3, 0.3], [1.0, 2.0, 3.0])

    with pytest.raises(ValueError):
        modul8_regresi.kuadrat_terkecil_orde2([0.0, 1.0], [1.0, 2.0])
    with pytest.raises(ValueError):
        modul8_regresi.kuadrat_terkecil_orde2([1.0, 1.0, 2.0, 2.0], [1.0, 1.1, 2.0, 2.1])

    with pytest.raises(ValueError):
        modul8_regresi.evaluate_fit([0.0, 1.0, 2.0], [0.0, 1.0, 4.0], 3.0, degree=3)
