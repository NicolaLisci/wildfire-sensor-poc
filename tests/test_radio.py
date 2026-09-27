import numpy as np
import pytest

from simulation.config import SimConfig
from simulation.core.radio import Ns3LoRaAdapter, SimpleLoRaLink, build_radio


def _radio(**over):
    return build_radio(SimConfig.from_dict({"radio": over}).values())


def _nodes(ds):
    return np.column_stack([np.asarray(ds, dtype=float), np.zeros(len(ds))])


def test_pdr_monotone_decreasing_with_distance():
    p = _radio().delivery_probability(_nodes([50, 200, 800, 3000, 20000]), np.zeros(2))
    assert np.all(np.diff(p) <= 0) and p[0] > p[-1]


def test_pdr_near_one_at_100m():
    assert _radio().delivery_probability(_nodes([100]), np.zeros(2))[0] > 0.999


def test_retries_increase_pdr():
    one = _radio(retries=1).delivery_probability(_nodes([6000]), np.zeros(2))[0]
    three = _radio(retries=3).delivery_probability(_nodes([6000]), np.zeros(2))[0]
    assert three > one


def test_higher_sf_reaches_further():
    sf7 = _radio(spreading_factor=7).delivery_probability(_nodes([5000]), np.zeros(2))[0]
    sf12 = _radio(spreading_factor=12).delivery_probability(_nodes([5000]), np.zeros(2))[0]
    assert sf12 > sf7


def test_rssi_matches_link_budget():
    r = _radio()
    assert isinstance(r, SimpleLoRaLink)
    # 14 + 2 + 3 - (40 + 29 * log10(1000)) = -108 dBm at 1 km
    assert abs(r.rssi(np.array([1000.0]))[0] - (-108.0)) < 1e-9


def test_ns3_stub():
    with pytest.raises(NotImplementedError):
        Ns3LoRaAdapter().delivery_probability(None, None)
    with pytest.raises(NotImplementedError):
        _radio(model="ns3")
