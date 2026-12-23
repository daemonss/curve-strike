"""Uji unit Modul 8 — Interpolasi & Regresi (aktifkan setelah solver selesai)."""

import pytest

from solvers import modul8_regresi


@pytest.mark.skip(reason="TODO: implementasi Modul 8 oleh Anggota 2.")
def test_lagrange_and_ols_references() -> None:
    # Acuan proposal OLS 3x3: (0, 0.1), (2, 0.9), (4, 1.5), (6, 1.7)
    # a = (0.09, 0.495, -0.0375), R^2 ~ 0.99871
    assert modul8_regresi is not None
