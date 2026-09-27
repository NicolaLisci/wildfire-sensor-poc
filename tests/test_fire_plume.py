import numpy as np
import pytest

from simulation.config import SimConfig
from simulation.core.fire import FarsiteAdapter, SimpleSpreadModel, build_fire
from simulation.core.plume import HysplitAdapter, ParametricPlumeModel, build_smoke
from simulation.core.scenario import ScenarioBatch

T = np.arange(0.0, 1801.0, 30.0)


def _models():
    v = SimConfig.from_dict({}).values()
    return build_fire(v), build_smoke(v)


def _conc(nodes, wind_dir=270.0, speed=5.0):
    fire, smoke = _models()
    b = ScenarioBatch.single(0.0, 0.0, wind_dir, speed)
    return smoke.concentration(b, np.array(nodes, dtype=float), T, fire)[0]  # [m, k]


def test_emission_grows_then_caps():
    fire = SimpleSpreadModel(ros_ms=0.05, fuel_load_kg_m2=1.5, ef_pm25_g_per_kg=12.0, burn_time_s=600.0, max_area_m2=20000.0)
    b = ScenarioBatch.single(0, 0, 270, 5)
    # cap reached at t = sqrt(20000/pi)/0.05 ~ 1596 s, then burn-out over 600 s
    q = fire.emission_rate(np.array([0.0, 60.0, 600.0, 1500.0, 1900.0, 3000.0]), b)[0]
    assert q[0] == 0.0 and q[1] < q[2] < q[3]
    assert 0.0 < q[4] < q[3] and q[5] == 0.0


def test_downwind_node_sees_more_than_crosswind_node():
    # wind FROM west (270) blows TOWARD east
    c = _conc([[300.0, 0.0], [0.0, 300.0]])
    assert c[0].max() > 10 * c[1].max()


def test_concentration_zero_before_arrival():
    c = _conc([[600.0, 0.0]])
    # arrival of the advected plume at 5 m/s: 120 s; diffusive front at 0.3 m/s: 2000 s
    assert c[0][T <= 90].max() == 0.0
    assert c[0][T >= 300].min() > 0.0


def test_concentration_decreases_with_distance():
    c = _conc([[200.0, 0.0], [600.0, 0.0]])
    assert c[0][-1] > c[1][-1] > 0.0


def test_upwind_node_sees_only_diffusive_term():
    c = _conc([[-150.0, 0.0], [150.0, 0.0]])
    assert c[0].max() > 0.0
    assert c[1].max() > 10 * c[0].max()


def test_calm_wind_is_roughly_isotropic():
    c = _conc([[150.0, 0.0], [0.0, 150.0], [-150.0, 0.0]], speed=0.0)
    m = c.max(axis=1)
    assert m.min() > 0.0 and m.max() / m.min() < 20.0


def test_vectorised_shape():
    fire, smoke = _models()
    b = ScenarioBatch(np.zeros(3), np.zeros(3), np.full(3, 270.0), np.full(3, 5.0), np.full(3, 30.0), np.full(3, 30.0))
    out = smoke.concentration(b, np.array([[100.0, 0.0], [200.0, 0.0]]), T, fire)
    assert out.shape == (3, 2, len(T))


def test_adapters_not_implemented():
    with pytest.raises(NotImplementedError):
        HysplitAdapter().concentration(None, None, None, None)
    with pytest.raises(NotImplementedError):
        FarsiteAdapter().emission_rate(None, None)
    with pytest.raises(NotImplementedError):
        build_smoke(SimConfig.from_dict({"plume": {"model": "hysplit"}}).values())


def test_order_of_magnitude_is_plausible():
    # sanity guard, not a validation: 10 min after ignition, 300 m downwind,
    # ground PM2.5 should sit between light haze and dense smoke
    c = _conc([[300.0, 0.0]], speed=5.0)
    at_10min = c[0][T == 600.0][0]
    assert 5.0 < at_10min < 5000.0


def test_emission_uses_fire_front_not_whole_area():
    fire = SimpleSpreadModel(ros_ms=0.05, fuel_load_kg_m2=1.5, ef_pm25_g_per_kg=12.0, burn_time_s=600.0, max_area_m2=20000.0)
    b = ScenarioBatch.single(0, 0, 270, 5)
    q = fire.emission_rate(np.array([300.0]), b)[0][0]
    # front perimeter 2*pi*15 m, advancing 0.05 m/s, 1.5 kg/m2, 12 g/kg -> ~85 g/s
    assert abs(q - 2 * np.pi * 15.0 * 0.05 * 1.5 * 12.0 * 1e6) / q < 1e-9


def test_spread_follows_briggs_rural_class_d():
    _, smoke = _models()
    x = np.array([100.0, 500.0, 1000.0])
    assert np.allclose(smoke._sy(x), 0.08 * x / np.sqrt(1 + 0.0001 * x))
    assert np.allclose(smoke._sz(x), 0.06 * x / np.sqrt(1 + 0.0015 * x))
