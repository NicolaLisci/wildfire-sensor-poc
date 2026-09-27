import numpy as np

from simulation.geo import LocalFrame, sample_disc, square_grid


def test_roundtrip_within_centimetres():
    f = LocalFrame(39.479912, 8.571033)
    lat, lon = f.to_latlon(500.0, -300.0)
    x, y = f.to_xy(lat, lon)
    assert abs(x - 500) < 0.01 and abs(y + 300) < 0.01


def test_roundtrip_vectorised():
    f = LocalFrame(39.479912, 8.571033)
    xs = np.array([0.0, 100.0, -900.0])
    ys = np.array([0.0, -100.0, 900.0])
    lat, lon = f.to_latlon(xs, ys)
    x2, y2 = f.to_xy(lat, lon)
    assert np.allclose(x2, xs, atol=0.01) and np.allclose(y2, ys, atol=0.01)


def test_sample_disc_inside_and_uniform():
    rng = np.random.default_rng(0)
    x, y = sample_disc(rng, 20000, 1000.0)
    r = np.hypot(x, y)
    assert r.max() <= 1000.0
    assert abs((r < 500).mean() - 0.25) < 0.02


def test_square_grid_centres_inside_disc():
    xs, ys, cx, cy = square_grid(1000.0, 50.0)
    assert len(xs) == 40 and len(ys) == 40
    assert np.all(np.hypot(cx, cy) <= 1000.0)
    assert 1100 < len(cx) < 1300  # pi*20^2 ~= 1257 cells
