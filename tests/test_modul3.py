"""Uji unit Modul 3 — Persamaan Nirlanjar (aktifkan setelah solver selesai)."""

import pytest

from solvers import modul3_nirlanjar


@pytest.mark.skip(reason="TODO: implementasi Modul 3 oleh Anggota 1.")
def test_bisection_and_secant_goal_crossing() -> None:
    # Bracket proposal: [0.90, 0.95] s -> tau* ~ 0.031688 s
    # Bisection berhenti pada (b - a)/2 < 1e-6 (iterasi 16, |f| ~ 1.29e-5 m)
    # Secant berhenti pada |f| < 1e-4 DAN |dtau| < 1e-6 (iterasi 3, |f| ~ 5.17e-11 m)
    assert modul3_nirlanjar is not None
