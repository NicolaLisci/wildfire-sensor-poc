from simulation.config import SimConfig
from simulation.core.cost import CostModel


def test_cost_per_km2():
    c = CostModel(SimConfig.from_dict({}).values()["cost"])
    s = c.summary(n_nodes=10, area_km2=2.0, protected_km2=1.0)
    assert s["hardware_per_node"] == 8 + 18 + 12 + 6 + 10 + 12 + 5 + 15
    assert s["deployment_per_node"] == 0  # decision 2026-09-27: installation done in-house
    assert s["total"] == 10 * 86 + 250
    assert s["per_km2"] == s["total"] / 2.0
    assert s["per_protected_ha"] == s["total"] / 100.0


def test_pm_only_node_has_no_voc_cost():
    c = CostModel(SimConfig.from_dict({}).values()["cost"], node_type="pms5003")
    assert c.summary(1, 1.0, 1.0)["hardware_per_node"] == 86 - 12


def test_no_protected_area_gives_none():
    c = CostModel(SimConfig.from_dict({}).values()["cost"])
    assert c.summary(1, 1.0, 0.0)["per_protected_ha"] is None
