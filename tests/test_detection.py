import numpy as np

from simulation.config import SimConfig
from simulation.core.detection import detection_matrix, first_detection_time
from simulation.core.factory import build_models
from simulation.core.scenario import ScenarioBatch
from simulation.core.terrain import StudyArea


def test_first_detection_requires_persistence():
    t = np.arange(0.0, 300.0, 30.0)
    s = np.zeros((1, 2, len(t)))
    s[0, 0, 3] = 2.0  # single spike: not enough with persistence 2
    s[0, 1, 4:6] = 1.5  # two consecutive samples
    det, conf = first_detection_time(s, t, threshold=1.0, persistence=2)
    assert np.isinf(det[0, 0])
    assert det[0, 1] == t[5]
    assert 0.0 < conf[0, 1] <= 1.0


def test_persistence_one_detects_first_crossing():
    t = np.arange(0.0, 300.0, 30.0)
    s = np.zeros((1, 1, len(t)))
    s[0, 0, 2:] = 1.0
    det, _ = first_detection_time(s, t, threshold=1.0, persistence=1)
    assert det[0, 0] == 60.0


def test_node_downwind_detects_and_upwind_does_not():
    v = SimConfig.from_dict({}).values()
    area = StudyArea(39.479912, 8.571033, 1000.0)
    models = build_models(v, area, None)
    batch = ScenarioBatch.single(0.0, 0.0, 270.0, 5.0)
    nodes = np.array([[250.0, 0.0], [-800.0, 0.0]])
    det, _ = detection_matrix(v, models, batch, nodes, np.random.default_rng(0))
    assert det[0, 0] < 600.0
    assert np.isinf(det[0, 1])
