"""Uji unit Modul 3 — Persamaan Nirlanjar."""

import math

import config
from solvers import modul3_nirlanjar, modul7_pdb


def test_bisection_and_secant_goal_crossing() -> None:
    kick = modul7_pdb.simulate_kick(26.0, 20.0, 15.0, method="rk4", dt=0.05, root_method="bisection")
    assert kick.crossing is not None
    assert kick.crossing.converged
    assert kick.crossing.residual < config.M3_TOL_POS

    kick_sec = modul7_pdb.simulate_kick(26.0, 20.0, 15.0, method="rk4", dt=0.05, root_method="secant")
    assert kick_sec.crossing is not None
    assert kick_sec.crossing.converged
    assert kick_sec.crossing.residual < config.M3_TOL_POS
    assert kick_sec.crossing.iterations < kick.crossing.iterations

    # Pastikan hasil waktu tumbukan kedua metode konsisten
    assert math.isclose(kick.goal_time or 0.0, kick_sec.goal_time or 0.0, abs_tol=1e-5)