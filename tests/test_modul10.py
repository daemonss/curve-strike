"""Uji unit Modul 10 — Optimasi (aktifkan setelah solver selesai)."""

import pytest

from solvers import modul10_optimasi


@pytest.mark.skip(reason="TODO: implementasi Modul 10 oleh Anggota 3.")
def test_optimizer_steps_and_bounds() -> None:
    # Pastikan GD, Newton (Sylvester check + fallback GD), dan SA menjaga z in [0, 1]^2
    assert modul10_optimasi is not None
