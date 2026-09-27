from simulation.api import service


def _m(cfg):
    return service.montecarlo(cfg, save=False)["results"]["metrics"]


def test_adaptive_stop_equals_fixed_run_of_the_same_size():
    a = _m({"monte_carlo": {"mode": "adaptive", "min_scenarios": 200, "max_scenarios": 6400, "target_half_width": 0.03}})
    n = a["adaptive"]["stopped_at"]
    assert a["n_scenarios"] == n and n in (200, 400, 800, 1600, 3200, 6400)
    f = _m({"monte_carlo": {"scenarios": n}})
    for k in ("p_detection", "p_within", "median_min", "p_alert_within_target"):
        assert a[k] == f[k]


def test_adaptive_stops_early_for_a_loose_target_and_respects_the_cap():
    loose = _m({"monte_carlo": {"mode": "adaptive", "min_scenarios": 200, "max_scenarios": 3200, "target_half_width": 0.2}})
    assert loose["adaptive"]["stopped_at"] == 200 and loose["adaptive"]["reason"] == "precision reached"
    tight = _m({"monte_carlo": {"mode": "adaptive", "min_scenarios": 200, "max_scenarios": 800, "target_half_width": 0.001}})
    assert tight["n_scenarios"] == 800 and tight["adaptive"]["reason"] == "maximum scenarios"
    assert tight["adaptive"]["achieved_half_width"] > 0.001


def test_fixed_runs_are_prefix_consistent():
    # scenario i does not depend on the run size (block-wise streams)
    from simulation.config import SimConfig
    from simulation.core.factory import study_area
    from simulation.core.scenario import make_scenarios_blocked

    v = SimConfig.from_dict({"weather": {"model": "monte_carlo"}}).values()
    area = study_area(v)
    a = make_scenarios_blocked(v, area, None, 130, seed=5, stream=0)
    b = make_scenarios_blocked(v, area, None, 1000, seed=5, stream=0)
    assert (a.ix == b.ix[:130]).all() and (a.wind_dir_deg == b.wind_dir_deg[:130]).all()
