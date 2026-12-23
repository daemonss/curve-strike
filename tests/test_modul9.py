"""Uji unit Modul 9 — Monte Carlo (aktifkan setelah solver selesai)."""

import pytest

from solvers import modul9_montecarlo


@pytest.mark.skip(reason="TODO: implementasi Modul 9 oleh Anggota 3.")
def test_xg_mc_seed_1_reference() -> None:
    # Acuan proposal: (26 m/s, 20 deg, 15 rad/s), sigma=(0.8, 1.2, 2.0), seed=1
    # N=5 -> p_hat=0.40, SE=0.2191; N=1000 -> p_hat=0.644
    assert modul9_montecarlo is not None
