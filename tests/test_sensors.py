import numpy as np

from simulation.config import SimConfig
from simulation.core.sensors import NodeSensorModel, build_sensor, first_order_response, sample_and_hold

DT = 5.0
T = np.arange(0.0, 1200.0 + DT, DT)


def _step(level=100.0, t0=400.0):
    c = np.where(T >= t0, level, 0.0)
    return np.broadcast_to(c, (1, 1, len(T))).copy()


def _model(node_type="fusion", **over):
    v = SimConfig.from_dict({"sensors": {"node_type": node_type, "pms": {"noise_sigma_ug_m3": 0.0}, "bme": {"noise_sigma": 0.0}, **over}}).values()
    return build_sensor(v)


def test_first_order_lag_reaches_63pct_at_tau():
    x = np.broadcast_to(np.where(T >= 100.0, 1.0, 0.0), (1, 1, len(T)))
    y = first_order_response(x, DT, tau=50.0)[0, 0]
    assert abs(y[T == 150.0][0] - (1 - np.exp(-1))) < 0.05
    assert y[T == 99.0 // DT * DT][0] == 0.0


def test_sample_and_hold_updates_only_on_samples():
    x = np.broadcast_to(T.astype(float), (1, 1, len(T)))
    y = sample_and_hold(x, T, 30.0)[0, 0]
    assert y[T == 29.0 // DT * DT][0] == 0.0
    assert y[T == 30.0][0] == 30.0 and y[T == 55.0][0] == 30.0


def test_warmup_ignored_when_network_already_running():
    m = _model("pms5003", pms={"warmup_s": 600.0, "noise_sigma_ug_m3": 0.0})
    s = m.anomaly_score(m.readings(_step(t0=0.0), T, np.random.default_rng(0)), T)[0, 0]
    assert s[T == 300.0][0] > 1.0


def test_warmup_masks_score_on_cold_start():
    m = _model("pms5003", cold_start=True, pms={"warmup_s": 600.0, "noise_sigma_ug_m3": 0.0})
    r = m.readings(_step(t0=0.0), T, np.random.default_rng(0))
    s = m.anomaly_score(r, T)[0, 0]
    assert s[T < 600.0].max() == 0.0
    assert s[T >= 700.0].min() > 1.0


def test_pm_only_node_ignores_voc():
    m = _model("pms5003")
    r = m.readings(_step(), T, np.random.default_rng(0))
    assert "pm25" in r and "pm1" in r and "pm10" in r
    assert abs(r["pm1"][0, 0, -1] / (r["pm25"][0, 0, -1]) - 0.7) < 0.05


def test_fusion_score_higher_than_pm_only_for_same_plume():
    conc = _step(level=20.0)  # below the PM threshold alone (25 above background)
    rng = np.random.default_rng(0)
    pm = _model("pms5003")
    fu = _model("fusion", bme={"noise_sigma": 0.0})
    s_pm = pm.anomaly_score(pm.readings(conc, T, rng), T)[0, 0, -1]
    s_fu = fu.anomaly_score(fu.readings(conc, T, rng), T)[0, 0, -1]
    assert s_fu > s_pm


def test_bme_only_uses_voc_proxy():
    m = _model("bme688", bme={"noise_sigma": 0.0})
    r = m.readings(_step(level=100.0), T, np.random.default_rng(0))
    s = m.anomaly_score(r, T)[0, 0]
    assert s[-1] > 0.0 and s[0] == 0.0


def test_noise_is_reproducible_with_seed():
    v = SimConfig.from_dict({}).values()
    m = build_sensor(v)
    a = m.readings(_step(), T, np.random.default_rng(3))["pm25"]
    b = m.readings(_step(), T, np.random.default_rng(3))["pm25"]
    assert np.array_equal(a, b)


def test_gain_scales_signal():
    lo = _model("pms5003", pms={"gain": 0.5, "noise_sigma_ug_m3": 0.0})
    hi = _model("pms5003", pms={"gain": 2.0, "noise_sigma_ug_m3": 0.0})
    rng = np.random.default_rng(0)
    assert hi.readings(_step(), T, rng)["pm25"][0, 0, -1] > lo.readings(_step(), T, rng)["pm25"][0, 0, -1]
    assert isinstance(lo, NodeSensorModel)


def _reference_lag(x, dt, tau):
    """The original loop implementation, kept as the reference."""
    a = np.exp(-dt / tau)
    y = np.empty_like(x, dtype=float)
    prev = np.zeros(x.shape[:-1])
    for k in range(x.shape[-1]):
        prev = a * prev + (1.0 - a) * x[..., k]
        y[..., k] = prev
    return y


def test_first_order_response_matches_the_reference_loop():
    rng = np.random.default_rng(0)
    x = rng.gamma(2.0, 50.0, (7, 5, 121))
    for tau in (5.0, 10.0, 30.0, 300.0):
        assert np.allclose(first_order_response(x, 30.0, tau), _reference_lag(x, 30.0, tau), rtol=1e-12, atol=1e-12)

