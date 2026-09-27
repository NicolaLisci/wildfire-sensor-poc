from simulation.config import Param, SimConfig, load_config


def test_default_yaml_loads_with_provenance():
    cfg = load_config("simulation/configs/sibiri_v1.yaml")
    assert cfg.area.radius_m.value == 1000
    assert cfg.fire.ef_pm25_g_per_kg.provenance == "literature"
    assert "Urbanski" in cfg.fire.ef_pm25_g_per_kg.source


def test_scalar_override_becomes_assumed_param():
    cfg = SimConfig.from_dict({"area": {"radius_m": 500}})
    assert cfg.area.radius_m == Param(value=500, provenance="assumed", source="config override")
    assert cfg.values()["area"]["radius_m"] == 500
    # untouched fields keep their defaults and provenance
    assert cfg.values()["seed"] == 42


def test_resolved_contains_provenance_for_every_leaf():
    cfg = SimConfig.from_dict({})
    resolved = cfg.resolved()
    assert resolved["radio"]["shadowing_sigma_db"]["provenance"] == "assumed"
    assert resolved["sensors"]["pms"]["tau_s"]["provenance"] == "literature"


def test_nested_partial_override_keeps_siblings():
    cfg = SimConfig.from_dict({"sensors": {"pms": {"pm_threshold_ug_m3": 40}}})
    v = cfg.values()
    assert v["sensors"]["pms"]["pm_threshold_ug_m3"] == 40
    assert v["sensors"]["pms"]["gain"] == 1.0


def test_invalid_provenance_rejected():
    import pytest

    with pytest.raises(Exception):
        SimConfig.from_dict({"area": {"radius_m": {"value": 1, "provenance": "guess"}}})
