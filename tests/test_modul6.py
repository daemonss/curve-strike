"""Uji unit Modul 6 — Turunan Numerik (aktifkan setelah solver selesai)."""

import pytest

from solvers import modul6_turunan


@pytest.mark.skip(reason="TODO: implementasi Modul 6 oleh Anggota 2.")
def test_finite_differences_polynomial_reference() -> None:
    # Acuan proposal: x(t) = 2t^3 - t^2 di t = 1.0 s, h = 0.05 s
    # Eksak: x'(1) = 4.0; maju = 4.255; mundur = 3.755; pusat = 4.005
    assert modul6_turunan is not None
