"""Regression guard: the v0 model must stay bit-identical (spec §1)."""
from simulation import legacy_v0

PINNED_DETECTED_PCT = 26.9
PINNED_WITHIN_10_PCT = 17.55
PINNED_MEDIAN_MIN = 9.172665351886852


def test_v0_baseline_is_bit_identical():
    cfg = legacy_v0.load_config("simulation/configs/sibiri_v0.json")
    cfg.scenarios = 2000
    res = legacy_v0.run(cfg)
    assert res["sensor_count"] == 25
    assert res["detected_pct"] == PINNED_DETECTED_PCT
    assert res["within_10_min_pct"] == PINNED_WITHIN_10_PCT
    assert res["median_detection_min"] == PINNED_MEDIAN_MIN
