"""Uji unit Modul 7 — PDB Euler & RK4."""

import math

from solvers import modul7_pdb


def test_projectile_analytical_no_drag_no_spin() -> None:
    params = {"g": 9.81, "kd": 0.0, "km": 0.0, "s": 0.0}
    theta = math.radians(30.0)
    state = (0.0, 0.0, 20.0 * math.cos(theta), 20.0 * math.sin(theta))

    # RK4 1 langkah dt = 1.0 s (exact untuk gerak parabola tanpa drag/spin)
    res_rk4 = modul7_pdb.rk4_step(state, 1.0, params)
    assert math.isclose(res_rk4[0], 17.3205, abs_tol=1e-4)
    assert math.isclose(res_rk4[1], 5.0950, abs_tol=1e-4)
    assert math.isclose(res_rk4[2], 17.3205, abs_tol=1e-4)
    assert math.isclose(res_rk4[3], 0.1900, abs_tol=1e-4)

    # dt == 0 mengembalikan state awal
    assert modul7_pdb.euler_step(state, 0.0, params) == state
    assert modul7_pdb.rk4_step(state, 0.0, params) == state


def test_simulate_kick_euler_vs_rk4() -> None:
    kick_rk4 = modul7_pdb.simulate_kick(26.0, 20.0, 15.0, method="rk4", dt=0.05)
    kick_euler = modul7_pdb.simulate_kick(26.0, 20.0, 15.0, method="euler", dt=0.05)
    assert kick_rk4.goal_y is not None
    assert kick_euler.goal_y is not None
    assert kick_rk4.outcome == "goal"