import numpy as np
import pytest

from simulation.config import SimConfig
from simulation.core.terrain import RiskLayer, StudyArea
from simulation.optimization.objectives import p_within
from simulation.optimization.placement import optimize_greedy, place

AREA = StudyArea(39.479912, 8.571033, 1000.0)


@pytest.mark.parametrize("strategy", ["hex", "square"])
@pytest.mark.parametrize("n", [1, 10, 27, 100])
def test_lattice_returns_exact_count_inside_disc(strategy, n):
    p = place(strategy, n, AREA, np.random.default_rng(0))
    assert p.shape == (n, 2)
    assert np.hypot(p[:, 0], p[:, 1]).max() <= 1000.0 + 1e-6
    assert len(np.unique(p.round(3), axis=0)) == n


def test_hex_spacing_is_regular():
    p = place("hex", 50, AREA, np.random.default_rng(0))
    d = np.hypot(*(p[:, None, :] - p[None, :, :]).transpose(2, 0, 1))
    np.fill_diagonal(d, np.inf)
    nn = d.min(axis=1)
    assert nn.max() / nn.min() < 1.01


def test_random_inside_disc():
    p = place("random", 40, AREA, np.random.default_rng(1))
    assert p.shape == (40, 2) and np.hypot(p[:, 0], p[:, 1]).max() <= 1000.0


def test_risk_based_respects_min_distance_and_prefers_risk():
    road = ("road", np.array([[-900.0, 0.0], [900.0, 0.0]]))
    layer = RiskLayer.from_features(AREA, [road], {"road": 1.0, "background": 0.02}, {"road": 120.0}, 25.0)
    p = place("risk_based", 20, AREA, np.random.default_rng(0), risk_layer=layer, min_distance_m=60.0)
    d = np.hypot(*(p[:, None, :] - p[None, :, :]).transpose(2, 0, 1))
    np.fill_diagonal(d, np.inf)
    assert d.min() >= 60.0 - 1e-9
    assert (np.abs(p[:, 1]) < 250).mean() > 0.6


def test_manual_roundtrip():
    lat, lon = AREA.frame.to_latlon(np.array([100.0, -200.0]), np.array([50.0, 300.0]))
    p = place("manual", 0, AREA, np.random.default_rng(0), manual_latlon=list(zip(lat, lon)))
    assert np.allclose(p, [[100.0, 50.0], [-200.0, 300.0]], atol=0.01)


def test_p_within():
    assert p_within(np.array([60.0, 120.0, np.inf, 900.0]), 600.0) == 0.5


def test_greedy_reaches_target_on_toy_case():
    cfg = SimConfig.from_dict({
        "area": {"radius_m": 300.0},
        "weather": {"model": "monte_carlo"},
        "placement": {"optimized": {"candidate_spacing_m": 100.0, "batch_scenarios": 150, "validation_scenarios": 150, "max_nodes": 12, "target_probability": 0.5}},
    })
    area = StudyArea(39.479912, 8.571033, 300.0)
    nodes, trace = optimize_greedy(cfg, area, None, np.zeros(2), np.random.default_rng(0))
    assert 1 <= len(nodes) <= 12
    # the stopping rule uses the independent validation batch, not the training batch
    assert trace[-1]["p_validation"] >= 0.5
    ps = [t["p_within_target"] for t in trace]
    assert all(b >= a - 1e-12 for a, b in zip(ps, ps[1:]))  # greedy is monotone


@pytest.mark.parametrize("strategy", ["hex", "square"])
@pytest.mark.parametrize("n", [7, 25, 40])
def test_lattice_choice_is_stable_under_float_noise(strategy, n):
    # ties on the outer ring must not be decided by 1-ULP differences, which
    # vary between CPUs (a Mac and the Linux container gave different layouts)
    a = place(strategy, n, StudyArea(39.479912, 8.571033, 1000.0), np.random.default_rng(0))
    b = place(strategy, n, StudyArea(39.479912, 8.571033, 1000.0 * (1 + 1e-12)), np.random.default_rng(0))
    key = lambda p: sorted(map(tuple, np.round(p, 3)))  # noqa: E731
    assert key(a) == key(b)


def test_hex_25_layout_is_pinned():
    p = place("hex", 25, AREA, np.random.default_rng(0))
    # symmetric under a 180° rotation: ties are broken by angle, not by rounding noise
    q = sorted(map(tuple, np.round(p, 3)))
    r = sorted(map(tuple, np.round(-p, 3)))
    assert q == r


@pytest.mark.parametrize("radius", [300.0, 1000.0, 3000.0])
def test_candidate_count_stays_bounded_for_large_areas(radius):
    from simulation.optimization.placement import candidate_lattice, hex_lattice

    cand = candidate_lattice(radius, spacing_m=80.0, max_candidates=600)
    assert 1 <= len(cand) <= 650
    if radius <= 1000.0:  # small areas keep the configured 80 m spacing
        assert len(cand) == len(hex_lattice(radius, 80.0))


def test_optimizer_scenarios_capped_by_env(monkeypatch):
    from simulation.optimization.placement import optimizer_batches

    monkeypatch.setenv("SIM_OPT_MAX_SCENARIOS", "800")
    assert optimizer_batches(2000, 2000) == (800, 800)
    monkeypatch.delenv("SIM_OPT_MAX_SCENARIOS")
    assert optimizer_batches(2000, 2000) == (2000, 2000)
