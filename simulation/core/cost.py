"""Per-node bill of materials and deployment cost (indicative, assumed)."""
from __future__ import annotations

HW_ITEMS = ("mcu_eur", "pm_sensor_eur", "voc_sensor_eur", "lora_eur", "battery_eur", "solar_eur", "pcb_eur", "enclosure_eur")


class CostModel:
    def __init__(self, cost_values: dict, node_type: str = "fusion"):
        self.c, self.node_type = cost_values, node_type

    def hardware_per_node(self) -> float:
        items = list(HW_ITEMS)
        if self.node_type == "pms5003":
            items.remove("voc_sensor_eur")
        if self.node_type == "bme688":
            items.remove("pm_sensor_eur")
        return float(sum(self.c[k] for k in items))

    def summary(self, n_nodes: int, area_km2: float, protected_km2: float) -> dict:
        hw, dep = self.hardware_per_node(), float(self.c["installation_eur"])
        total = n_nodes * (hw + dep) + float(self.c.get("gateway_eur", 0.0))
        return {
            "hardware_per_node": hw,
            "deployment_per_node": dep,
            "gateway": float(self.c.get("gateway_eur", 0.0)),
            "hardware_total": n_nodes * hw,
            "deployment_total": n_nodes * dep,
            "total": total,
            "per_km2": total / area_km2 if area_km2 > 0 else None,
            "protected_km2": protected_km2,
            "per_protected_ha": total / (protected_km2 * 100.0) if protected_km2 > 0 else None,
            "provenance": "assumed (indicative prices, editable in config.cost)",
        }
