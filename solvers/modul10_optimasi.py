"""Modul 10 — Optimasi: Gradient Descent, Newton, dan Simulated Annealing (AI Coach).

Penanggung jawab: Muhammad Arrafi Reva Razqana Arassy (Pre-Kick Analytics & AI Coach)

Domain: theta in [10, 38] deg, spin in [-30, 30] rad/s (dinormalisasi ke [0, 1]^2).
Penalti pagar memakai softplus kuadratik mulus; penalti spin dinormalisasi (s / 30)^2.
Untuk Newton 2x2, periksa syarat Sylvester: H[0][0] > 1e-6 DAN det(H) > 1e-6;
jika gagal (tidak definit positif), fallback ke langkah Gradient Descent.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
import math
import random
import time

import config
from solvers import modul7_pdb
from solvers.contracts import OptimStep, State

# Bobot fungsi biaya mulus J(theta, s) sesuai desain proposal & eksperimen
W_TARGET = 1.2
W_WALL = 10.0
W_KEEPER = 3.2
SIGMA_KEEPER = 0.40
W_CROSSBAR = 8.0
W_SPIN = 0.08
SOFTPLUS_BETA = 6.0

# Ambang definit positif Sylvester & langkah beda hingga default
SYLVESTER_EPS = 1e-6
DEFAULT_FD_STEP = 0.01


@dataclass(frozen=True)
class OptimizationResult:
    """Ringkasan hasil optimasi AI Coach untuk satu metode (GD / Newton / SA)."""

    method: str
    best_theta_deg: float
    best_spin: float
    best_cost: float
    wall_y: float
    goal_y: float
    evals: int
    history: list[OptimStep]
    elapsed_ms: float


def _clamp(value: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, value))


def _clamp01(value: float) -> float:
    return _clamp(value, 0.0, 1.0)


def normalize_params(theta_deg: float, spin: float) -> tuple[float, float]:
    """Petakan parameter fisik (theta_deg, spin) ke domain ternormalisasi [0, 1]^2."""
    th_min, th_max = config.M10_THETA_BOUNDS
    s_min, s_max = config.M10_SPIN_BOUNDS
    z0 = _clamp01((theta_deg - th_min) / (th_max - th_min))
    z1 = _clamp01((spin - s_min) / (s_max - s_min))
    return (z0, z1)


def denormalize_params(z: tuple[float, float]) -> tuple[float, float]:
    """Petakan koordinat ternormalisasi z in [0, 1]^2 kembali ke (theta_deg, spin)."""
    th_min, th_max = config.M10_THETA_BOUNDS
    s_min, s_max = config.M10_SPIN_BOUNDS
    z0 = _clamp01(z[0])
    z1 = _clamp01(z[1])
    return (th_min + z0 * (th_max - th_min), s_min + z1 * (s_max - s_min))


def softplus_wall_penalty(d: float, beta: float = SOFTPLUS_BETA) -> float:
    """Penalti pagar mulus phi_wall(d) = [ln(1 + exp(beta * d)) / beta]^2.

    Bersifat C^inf mulus tanpa lonjakan diskontinu sehingga turunan numerik
    untuk Gradient Descent dan Newton tetap terdefinisi stabil.
    """
    if beta <= 0.0:
        raise ValueError(f"beta harus lebih besar dari 0, diterima: {beta}")

    x = beta * d
    if x > 30.0:
        # Untuk x besar, ln(1 + exp(x)) ~= x sehingga softplus ~= d (cegah overflow)
        sp = d
    elif x < -30.0:
        sp = 0.0
    else:
        sp = math.log1p(math.exp(x)) / beta
    return sp * sp


def evaluate_kick_smooth(
    theta_deg: float,
    spin: float,
    *,
    v0: float = config.M10_DEFAULT_V0,
    dt: float = config.DEFAULT_DT,
) -> tuple[float, float]:
    """Integrasikan lintasan secara mulus memakai `modul7_pdb.rk4_step` hingga x = GOAL_X.

    Berbeda dari `simulate_kick()` yang berhenti dini saat menabrak pagar, fungsi
    ini tetap melanjutkan integrasi hingga garis gawang agar nilai `(y_wall, y_goal)`
    berubah kontinu terhadap `(theta_deg, spin)` bagi turunan beda hingga.
    """
    if dt <= 0.0:
        raise ValueError(f"dt harus lebih besar dari 0, diterima: {dt}")

    theta_rad = math.radians(theta_deg)
    params = {
        "g": config.GRAVITY,
        "kd": config.KD,
        "km": config.KM,
        "s": spin,
    }
    state: State = (
        config.KICK_X,
        config.KICK_Y,
        v0 * math.cos(theta_rad),
        v0 * math.sin(theta_rad),
    )

    y_wall: float | None = None
    y_goal: float | None = None
    max_steps = max(1, int(config.MAX_FLIGHT_TIME / dt))

    for _ in range(max_steps):
        nxt = modul7_pdb.rk4_step(state, dt, params)

        if y_wall is None and state[0] <= config.WALL_X <= nxt[0]:
            dx = nxt[0] - state[0]
            frac = (config.WALL_X - state[0]) / dx if dx != 0.0 else 0.0
            y_wall = state[1] + frac * (nxt[1] - state[1])

        if nxt[0] >= config.GOAL_X:
            dx = nxt[0] - state[0]
            frac = (config.GOAL_X - state[0]) / dx if dx != 0.0 else 0.0
            y_goal = state[1] + frac * (nxt[1] - state[1])
            break

        state = nxt
        if state[1] < -2.0:
            break

    return (y_wall if y_wall is not None else -1.0, y_goal if y_goal is not None else -1.5)


def cost_function(
    theta_deg: float,
    spin: float,
    *,
    v0: float = config.M10_DEFAULT_V0,
    y_target: float = config.M10_TARGET_Y,
    y_gk: float = config.GOALKEEPER_INIT_Y,
    dt: float = config.DEFAULT_DT,
) -> float:
    """Evaluasi biaya mulus J(theta, spin) dengan memanggil simulasi RK4 (Modul 7).

    Komponen biaya:
      - Jarak kuadrat ke target pojok atas `y_target`
      - Penalti softplus kuadratik menabrak pagar betis (`WALL_TOP_Y - y_wall`)
      - Gundukan Gaussian area jangkauan kiper di sekitar `y_gk`
      - Penalti softplus kuadratik melambung di atas mistar (`y_goal - GOAL_MAX_Y`)
      - Regularisasi spin ternormalisasi `(spin / 30)^2`
    """
    y_wall, y_goal = evaluate_kick_smooth(theta_deg, spin, v0=v0, dt=dt)

    term_target = W_TARGET * ((y_goal - y_target) ** 2)
    term_wall = W_WALL * softplus_wall_penalty(config.WALL_TOP_Y - y_wall, beta=SOFTPLUS_BETA)
    term_keeper = W_KEEPER * math.exp(-((y_goal - y_gk) ** 2) / (2.0 * (SIGMA_KEEPER ** 2)))
    term_bar = W_CROSSBAR * softplus_wall_penalty(y_goal - config.GOAL_MAX_Y, beta=SOFTPLUS_BETA)
    term_spin = W_SPIN * ((spin / 30.0) ** 2)

    return term_target + term_wall + term_keeper + term_bar + term_spin


def _central_gradient(
    z: tuple[float, float],
    cost_fn: Callable[[tuple[float, float]], float],
    h: float,
) -> tuple[float, float]:
    """Hitung gradien numerik 2D memakai beda pusat (terbatas di dalam [0, 1]^2)."""
    z0_p = _clamp01(z[0] + h)
    z0_m = _clamp01(z[0] - h)
    z1_p = _clamp01(z[1] + h)
    z1_m = _clamp01(z[1] - h)

    fp0 = cost_fn((z0_p, z[1]))
    fm0 = cost_fn((z0_m, z[1]))
    f0p = cost_fn((z[0], z1_p))
    f0m = cost_fn((z[0], z1_m))

    span0 = z0_p - z0_m
    span1 = z1_p - z1_m
    g0 = (fp0 - fm0) / span0 if span0 > 0.0 else 0.0
    g1 = (f0p - f0m) / span1 if span1 > 0.0 else 0.0
    return (g0, g1)


def gradient_descent_step(
    z: tuple[float, float],
    cost_fn: Callable[[tuple[float, float]], float],
    rate: float,
    *,
    h: float = DEFAULT_FD_STEP,
    max_step: float | None = None,
) -> OptimStep:
    """Satu langkah Gradient Descent pada domain ternormalisasi z in [0, 1]^2."""
    if rate <= 0.0:
        raise ValueError(f"rate harus lebih besar dari 0, diterima: {rate}")
    if h <= 0.0:
        raise ValueError(f"h harus lebih besar dari 0, diterima: {h}")
    if max_step is not None and max_step <= 0.0:
        raise ValueError(f"max_step harus lebih besar dari 0, diterima: {max_step}")

    g0, g1 = _central_gradient(z, cost_fn, h)
    step0 = rate * g0
    step1 = rate * g1
    if max_step is not None:
        step0 = _clamp(step0, -max_step, max_step)
        step1 = _clamp(step1, -max_step, max_step)

    cand = (_clamp01(z[0] - step0), _clamp01(z[1] - step1))
    cand_cost = cost_fn(cand)
    detail = f"gd grad=({g0:.4f},{g1:.4f}) step=({step0:.4f},{step1:.4f})"
    return OptimStep(candidate=cand, cost=cand_cost, accepted=True, detail=detail)


def newton_step(
    z: tuple[float, float],
    current_cost: float,
    cost_fn: Callable[[tuple[float, float]], float],
    fallback_rate: float,
    max_step: float = 0.20,
    *,
    h: float = DEFAULT_FD_STEP,
    fallback_max_step: float | None = None,
) -> OptimStep:
    """Satu langkah Newton 2x2 (cek definit positif Sylvester + fallback GD).

    Syarat definit positif matriks Hessian simetris 2x2 (kriteria Sylvester):
        H[0][0] > 1e-6  DAN  det(H) = H[0][0]*H[1][1] - H[0][1]^2 > 1e-6.
    Bila tidak terpenuhi (atau z berada tepat di tepi domain sehingga stensil
    Hessian pusat terpotong), metode otomatis fallback ke langkah Gradient Descent.
    Kandidat hanya diterima jika `cand_cost <= current_cost`.
    """
    if fallback_rate <= 0.0:
        raise ValueError(f"fallback_rate harus lebih besar dari 0, diterima: {fallback_rate}")
    if max_step <= 0.0:
        raise ValueError(f"max_step harus lebih besar dari 0, diterima: {max_step}")
    if h <= 0.0:
        raise ValueError(f"h harus lebih besar dari 0, diterima: {h}")

    z0, z1 = z
    z0_p = _clamp01(z0 + h)
    z0_m = _clamp01(z0 - h)
    z1_p = _clamp01(z1 + h)
    z1_m = _clamp01(z1 - h)

    fp0 = cost_fn((z0_p, z1))
    fm0 = cost_fn((z0_m, z1))
    f0p = cost_fn((z0, z1_p))
    f0m = cost_fn((z0, z1_m))

    span0 = z0_p - z0_m
    span1 = z1_p - z1_m
    g0 = (fp0 - fm0) / span0 if span0 > 0.0 else 0.0
    g1 = (f0p - f0m) / span1 if span1 > 0.0 else 0.0

    # Evaluasi Hessian pusat 2x2 bila kedua koordinat berada di interior [h, 1 - h]
    interior = (z0 >= h and z0 <= 1.0 - h) and (z1 >= h and z1 <= 1.0 - h)
    used_newton = False
    h00 = h11 = h01 = det = 0.0

    if interior:
        fpp = cost_fn((z0 + h, z1 + h))
        fpm = cost_fn((z0 + h, z1 - h))
        fmp = cost_fn((z0 - h, z1 + h))
        fmm = cost_fn((z0 - h, z1 - h))

        h00 = (fp0 - 2.0 * current_cost + fm0) / (h * h)
        h11 = (f0p - 2.0 * current_cost + f0m) / (h * h)
        h01 = (fpp - fpm - fmp + fmm) / (4.0 * h * h)
        det = h00 * h11 - h01 * h01

        if h00 > SYLVESTER_EPS and det > SYLVESTER_EPS:
            d0 = _clamp((h11 * g0 - h01 * g1) / det, -max_step, max_step)
            d1 = _clamp((-h01 * g0 + h00 * g1) / det, -max_step, max_step)
            used_newton = True

    if not used_newton:
        d0 = fallback_rate * g0
        d1 = fallback_rate * g1
        if fallback_max_step is not None:
            d0 = _clamp(d0, -fallback_max_step, fallback_max_step)
            d1 = _clamp(d1, -fallback_max_step, fallback_max_step)

    cand = (_clamp01(z0 - d0), _clamp01(z1 - d1))
    cand_cost = cost_fn(cand)
    accepted = cand_cost <= current_cost
    mode = "newton" if used_newton else "newton_fallback_gd"
    status = "accept" if accepted else "reject"
    detail = f"{mode} ({status}) h00={h00:.3f} det={det:.3f} step=({d0:.4f},{d1:.4f})"
    return OptimStep(candidate=cand, cost=cand_cost, accepted=accepted, detail=detail)


def annealing_step(
    z: tuple[float, float],
    current_cost: float,
    iteration: int,
    cost_fn: Callable[[tuple[float, float]], float],
    rng: random.Random,
    *,
    t0: float = config.M10_SA_T0,
    gamma: float = config.M10_SA_GAMMA,
) -> OptimStep:
    """Satu langkah Simulated Annealing dengan jadwal T_k = T0 * gamma^(k-1).

    Kandidat baru dibangkitkan secara seragam dalam radius yang menyusut seiring
    pendinginan suhu. Selalu menyimpan biaya kandidat pada `OptimStep.cost`,
    termasuk ketika kandidat ditolak oleh kriteria Metropolis.
    """
    if iteration < 1:
        raise ValueError(f"iteration harus >= 1, diterima: {iteration}")
    if t0 <= 0.0:
        raise ValueError(f"t0 harus lebih besar dari 0, diterima: {t0}")
    if not (0.0 < gamma <= 1.0):
        raise ValueError(f"gamma harus berada pada (0, 1], diterima: {gamma}")

    temp = t0 * (gamma ** (iteration - 1))
    radius = 0.16 + 0.35 * temp
    cand = (
        _clamp01(z[0] + rng.uniform(-radius, radius)),
        _clamp01(z[1] + rng.uniform(-radius, radius)),
    )
    cand_cost = cost_fn(cand)
    delta = cand_cost - current_cost

    if delta <= 0.0:
        accepted = True
        prob = 1.0
        reason = "downhill"
    else:
        prob = math.exp(-delta / max(temp, 1e-12))
        u = rng.random()
        accepted = u < prob
        reason = "uphill_accept" if accepted else "reject"

    detail = f"sa ({reason}) T={temp:.4f} dJ={delta:+.4f} P={prob:.4f}"
    return OptimStep(candidate=cand, cost=cand_cost, accepted=accepted, detail=detail)


def optimize_kick(
    v0: float,
    start_theta: float,
    start_spin: float,
    *,
    method: str = "sa",
    max_iter: int = 45,
    seed: int = 42,
    y_target: float = config.M10_TARGET_Y,
    y_gk: float = config.GOALKEEPER_INIT_Y,
    gd_rate: float = 0.008,
    gd_max_step: float | None = 0.06,
    newton_max_step: float = 0.10,
    sa_t0: float = config.M10_SA_T0,
    sa_gamma: float = config.M10_SA_GAMMA,
) -> OptimizationResult:
    """Jalankan optimasi penuh AI Coach memakai salah satu metode: 'gd', 'newton', atau 'sa'."""
    method_key = method.strip().lower()
    if method_key not in ("gd", "newton", "sa"):
        raise ValueError(f"Metode optimasi tidak dikenal: {method!r}. Pilih 'gd', 'newton', atau 'sa'.")
    if max_iter < 1:
        raise ValueError(f"max_iter harus >= 1, diterima: {max_iter}")

    t_start = time.perf_counter()
    eval_count = 0

    def cost_z(z: tuple[float, float]) -> float:
        nonlocal eval_count
        eval_count += 1
        theta_deg, spin = denormalize_params(z)
        return cost_function(theta_deg, spin, v0=v0, y_target=y_target, y_gk=y_gk)

    z = normalize_params(start_theta, start_spin)
    current_cost = cost_z(z)
    best_z = z
    best_cost = current_cost
    history: list[OptimStep] = []
    rng = random.Random(seed)

    for k in range(1, max_iter + 1):
        if method_key == "gd":
            step = gradient_descent_step(z, cost_z, gd_rate, max_step=gd_max_step)
        elif method_key == "newton":
            step = newton_step(
                z,
                current_cost,
                cost_z,
                fallback_rate=gd_rate,
                max_step=newton_max_step,
                fallback_max_step=gd_max_step,
            )
        else:
            step = annealing_step(z, current_cost, k, cost_z, rng, t0=sa_t0, gamma=sa_gamma)

        history.append(step)
        if step.accepted:
            z = step.candidate
            current_cost = step.cost
            if current_cost < best_cost:
                best_z = z
                best_cost = current_cost

    best_theta, best_spin = denormalize_params(best_z)
    wall_y, goal_y = evaluate_kick_smooth(best_theta, best_spin, v0=v0)
    elapsed_ms = (time.perf_counter() - t_start) * 1000.0

    return OptimizationResult(
        method=method_key,
        best_theta_deg=best_theta,
        best_spin=best_spin,
        best_cost=best_cost,
        wall_y=wall_y,
        goal_y=goal_y,
        evals=eval_count,
        history=history,
        elapsed_ms=elapsed_ms,
    )
