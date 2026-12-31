"""Uji unit Modul 6 — Turunan Numerik."""

import math

import pytest

import config
from solvers import modul6_turunan


def _sample_rk4_kick_trajectory(
    v0: float,
    theta_deg: float,
    spin: float,
    dt: float,
    steps: int,
) -> tuple[list[float], list[float], list[tuple[float, float]]]:
    """Bangkitkan lintasan RK4 acuan untuk menguji turunan numerik tanpa bergantung pada stub Modul 7."""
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

    def rk4(st: tuple[float, float, float, float]) -> tuple[float, float, float, float]:
        k1 = deriv(st)
        k2 = deriv(tuple(st[i] + 0.5 * dt * k1[i] for i in range(4)))  # type: ignore[arg-type]
        k3 = deriv(tuple(st[i] + 0.5 * dt * k2[i] for i in range(4)))  # type: ignore[arg-type]
        k4 = deriv(tuple(st[i] + dt * k3[i] for i in range(4)))  # type: ignore[arg-type]
        return tuple(
            st[i] + (dt / 6.0) * (k1[i] + 2.0 * k2[i] + 2.0 * k3[i] + k4[i])
            for i in range(4)
        )  # type: ignore[return-value]

    theta = math.radians(theta_deg)
    state = (config.KICK_X, config.KICK_Y, v0 * math.cos(theta), v0 * math.sin(theta))
    xs = [state[0]]
    ys = [state[1]]
    exact_vels = [(state[2], state[3])]
    for _ in range(steps):
        state = rk4(state)
        xs.append(state[0])
        ys.append(state[1])
        exact_vels.append((state[2], state[3]))
    return xs, ys, exact_vels


def test_finite_differences_polynomial_reference() -> None:
    # Acuan proposal: x(t) = 2t^3 - t^2 di t = 1.0 s, h = 0.05 s
    # Eksak: x'(1) = 4.0; maju = 4.255; mundur = 3.755; pusat = 4.005
    def f(t: float) -> float:
        return 2.0 * t**3 - t**2

    t = 1.0
    h = 0.05
    exact = 4.0

    fwd = modul6_turunan.beda_maju(f(t), f(t + h), h)
    bwd = modul6_turunan.beda_mundur(f(t - h), f(t), h)
    ctr = modul6_turunan.beda_pusat(f(t - h), f(t + h), h)

    assert math.isclose(fwd, 4.255, abs_tol=1e-12)
    assert math.isclose(bwd, 3.755, abs_tol=1e-12)
    assert math.isclose(ctr, 4.005, abs_tol=1e-12)
    assert abs(ctr - exact) < abs(fwd - exact)
    assert abs(ctr - exact) < abs(bwd - exact)


def test_central_exact_quadratic_and_convergence_order() -> None:
    def quad(t: float) -> float:
        return 3.5 * t**2 - 2.0 * t + 1.25

    t0 = 1.2
    h = 0.05
    assert math.isclose(
        modul6_turunan.beda_pusat(quad(t0 - h), quad(t0 + h), h),
        7.0 * t0 - 2.0,
        abs_tol=1e-12,
    )

    exact_cos = math.cos(1.0)
    h1, h2 = 0.1, 0.05
    err_fwd_1 = abs(modul6_turunan.beda_maju(math.sin(1.0), math.sin(1.0 + h1), h1) - exact_cos)
    err_fwd_2 = abs(modul6_turunan.beda_maju(math.sin(1.0), math.sin(1.0 + h2), h2) - exact_cos)
    err_bwd_1 = abs(modul6_turunan.beda_mundur(math.sin(1.0 - h1), math.sin(1.0), h1) - exact_cos)
    err_bwd_2 = abs(modul6_turunan.beda_mundur(math.sin(1.0 - h2), math.sin(1.0), h2) - exact_cos)
    err_ctr_1 = abs(
        modul6_turunan.beda_pusat(math.sin(1.0 - h1), math.sin(1.0 + h1), h1) - exact_cos
    )
    err_ctr_2 = abs(
        modul6_turunan.beda_pusat(math.sin(1.0 - h2), math.sin(1.0 + h2), h2) - exact_cos
    )

    # Saat h dibagi dua: galat O(h) turun ~2x, galat O(h^2) turun ~4x
    assert 1.8 < err_fwd_1 / err_fwd_2 < 2.2
    assert 1.8 < err_bwd_1 / err_bwd_2 < 2.2
    assert 3.8 < err_ctr_1 / err_ctr_2 < 4.2


def test_compute_velocities_boundaries_and_schemes() -> None:
    dt = 0.05
    times = [i * dt for i in range(11)]
    xs = [20.0 * t for t in times]
    ys = [0.11 + 8.0 * t - 0.5 * config.GRAVITY * t**2 for t in times]

    vels_central = modul6_turunan.compute_velocities(xs, ys, dt, interior_scheme="central")
    vels_forward = modul6_turunan.compute_velocities(xs, ys, dt, interior_scheme="forward")

    assert len(vels_central) == len(xs)
    assert len(vels_forward) == len(xs)

    # Titik awal selalu beda maju dan titik akhir selalu beda mundur
    expected_start = (
        modul6_turunan.beda_maju(xs[0], xs[1], dt),
        modul6_turunan.beda_maju(ys[0], ys[1], dt),
    )
    expected_end = (
        modul6_turunan.beda_mundur(xs[-2], xs[-1], dt),
        modul6_turunan.beda_mundur(ys[-2], ys[-1], dt),
    )
    assert vels_central[0] == expected_start
    assert vels_forward[0] == expected_start
    assert vels_central[-1] == expected_end
    assert vels_forward[-1] == expected_end

    # Beda pusat eksak pada posisi kuadratik (parabola ideal), sedangkan beda maju bergalat O(dt)
    for i in range(1, len(times) - 1):
        vy_exact = 8.0 - config.GRAVITY * times[i]
        assert math.isclose(vels_central[i][0], 20.0, abs_tol=1e-11)
        assert math.isclose(vels_central[i][1], vy_exact, abs_tol=1e-11)
        assert math.isclose(
            vels_forward[i][1],
            modul6_turunan.beda_maju(ys[i], ys[i + 1], dt),
            abs_tol=1e-12,
        )
        assert abs(vels_forward[i][1] - vy_exact) > 0.2

    # Kasus minimal 2 titik
    vels_two = modul6_turunan.compute_velocities(xs[:2], ys[:2], dt)
    assert vels_two == [expected_start, (
        modul6_turunan.beda_mundur(xs[0], xs[1], dt),
        modul6_turunan.beda_mundur(ys[0], ys[1], dt),
    )]


def test_compute_velocities_on_curved_kick_trajectory() -> None:
    dt = config.DEFAULT_DT
    xs, ys, exact_vels = _sample_rk4_kick_trajectory(
        config.DEFAULT_V0, config.DEFAULT_THETA_DEG, config.DEFAULT_SPIN, dt, steps=19
    )

    vels_central = modul6_turunan.compute_velocities(xs, ys, dt, interior_scheme="central")
    vels_forward = modul6_turunan.compute_velocities(xs, ys, dt, interior_scheme="forward")

    # Cek kriteria keberhasilan proposal di titik dalam: |v_num - v_RK4| < 1e-2 m/s
    for i in range(1, len(xs) - 1):
        err_vx = abs(vels_central[i][0] - exact_vels[i][0])
        err_vy = abs(vels_central[i][1] - exact_vels[i][1])
        assert err_vx < 1e-2
        assert err_vy < 1e-2

    # Verifikasi angka acuan proposal di t = 0.50 s (indeks 10) dan ujung akhir t = 0.95 s (indeks 19)
    speed_central_mid, _ = modul6_turunan.speed_and_angle(*vels_central[10])
    speed_forward_mid, _ = modul6_turunan.speed_and_angle(*vels_forward[10])
    speed_rk4_mid, _ = modul6_turunan.speed_and_angle(*exact_vels[10])
    speed_end, _ = modul6_turunan.speed_and_angle(*vels_central[-1])

    assert abs(speed_central_mid - speed_rk4_mid) < abs(speed_forward_mid - speed_rk4_mid)
    assert math.isclose(speed_central_mid, 76.502, abs_tol=0.01)
    assert math.isclose(speed_forward_mid, 75.899, abs_tol=0.01)
    assert math.isclose(speed_end, 69.103, abs_tol=0.05)


def test_speed_and_angle() -> None:
    speed0, angle0 = modul6_turunan.speed_and_angle(10.0, 0.0)
    assert math.isclose(speed0, 36.0, abs_tol=1e-12)
    assert math.isclose(angle0, 0.0, abs_tol=1e-12)

    speed_up, angle_up = modul6_turunan.speed_and_angle(3.0, 4.0)
    assert math.isclose(speed_up, 18.0, abs_tol=1e-12)
    assert math.isclose(angle_up, math.atan2(4.0, 3.0), abs_tol=1e-12)

    speed_down, angle_down = modul6_turunan.speed_and_angle(15.0, -5.0)
    assert math.isclose(speed_down, 3.6 * math.hypot(15.0, -5.0), abs_tol=1e-12)
    assert angle_down < 0.0
    assert math.isclose(angle_down, math.atan2(-5.0, 15.0), abs_tol=1e-12)

    assert modul6_turunan.speed_and_angle(0.0, 0.0) == (0.0, 0.0)


def test_modul6_input_validation() -> None:
    for invalid_h in (0.0, -0.05, math.nan, math.inf):
        with pytest.raises(ValueError):
            modul6_turunan.beda_maju(1.0, 2.0, invalid_h)
        with pytest.raises(ValueError):
            modul6_turunan.beda_mundur(1.0, 2.0, invalid_h)
        with pytest.raises(ValueError):
            modul6_turunan.beda_pusat(1.0, 2.0, invalid_h)
        with pytest.raises(ValueError):
            modul6_turunan.compute_velocities([0.0, 1.0], [0.0, 1.0], invalid_h)

    with pytest.raises(ValueError):
        modul6_turunan.compute_velocities([0.0, 1.0], [0.0], 0.05)

    with pytest.raises(ValueError):
        modul6_turunan.compute_velocities([], [], 0.05)

    with pytest.raises(ValueError):
        modul6_turunan.compute_velocities([0.0], [0.0], 0.05)

    with pytest.raises(ValueError):
        modul6_turunan.compute_velocities([0.0, 1.0, 2.0], [0.0, 1.0, 2.0], 0.05, interior_scheme="backward")
