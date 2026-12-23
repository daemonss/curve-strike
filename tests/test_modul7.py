"""Uji unit Modul 7 — PDB Euler & RK4 (aktifkan setelah solver selesai)."""

import pytest

from solvers import modul7_pdb


@pytest.mark.skip(reason="TODO: implementasi Modul 7 oleh Anggota 1.")
def test_projectile_analytical_no_drag_no_spin() -> None:
    # Acuan proposal: Cd=0, s=0, v0=20 m/s, theta=30 deg, y0=0, t=1.0 s
    # x = 17.3205 m, y = 5.0950 m, vx = 17.3205 m/s, vy = 0.1900 m/s
    assert modul7_pdb is not None
