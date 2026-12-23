"""Uji kontrak & konstanta fisika bersama (langsung lulus di Hari 1)."""

import math

import config
from solvers.contracts import KickResult, MonteCarloResult, OptimStep, RegressionFit, RootResult


def test_physics_constants_match_proposal() -> None:
    assert math.isclose(config.GRAVITY, 9.81)
    assert math.isclose(config.BALL_MASS, 0.43)
    assert math.isclose(config.BALL_RADIUS, 0.11)
    assert math.isclose(config.BALL_AREA, 0.03801327, rel_tol=1e-5)
    assert math.isclose(config.KD, 0.013537, rel_tol=1e-4)
    assert math.isclose(config.KM, 0.01, rel_tol=1e-6)


def test_pitch_geometry_consistency() -> None:
    assert math.isclose(config.WALL_TOP_Y, 2.06)
    assert math.isclose(config.GOAL_MIN_Y, 0.11)
    assert math.isclose(config.GOAL_MAX_Y, 2.33)
    assert config.WALL_X < config.GOALKEEPER_X < config.GOAL_X


def test_contract_dataclasses_construct() -> None:
    r = RootResult(tau=0.031688, residual=5.17e-11, iterations=3, converged=True, method="secant")
    k = KickResult(times=[0.0], states=[(0.0, 0.11, 24.4, 8.9)], outcome="goal", crossing=r)
    reg = RegressionFit(degree=2, coeffs=(0.09, 0.495, -0.0375), rmse=0.022, r2=0.9987, y_pred_goal=1.635)
    mc = MonteCarloResult(n_samples=5, seed=1, xg=0.40, std_error=0.2191, goals=2, wall_hits=0, misses=3, goal_ys=[], elapsed_ms=1.0)
    opt = OptimStep(candidate=(20.0, 15.0), cost=0.1, accepted=True, detail="init")
    assert k.crossing == r
    assert reg.degree == 2
    assert mc.goals + mc.wall_hits + mc.misses == mc.n_samples
    assert opt.accepted
