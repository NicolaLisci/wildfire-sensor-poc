"""Chunk-invariant random streams.

Scenarios are drawn from their own stream. Sensor noise comes from one
stream per (channel, block of BLOCK scenarios, node), so results do not
depend on how the computation is split in memory (spec §18).
"""
from __future__ import annotations

import zlib

import numpy as np

BLOCK = 50


def _channel_id(channel: str) -> int:
    return zlib.crc32(channel.encode()) & 0x7FFFFFFF


class NoiseSource:
    def __init__(self, seed: int, stream: int = 0):
        self.seed, self.stream = int(seed), int(stream)

    def normal(self, channel: str, sigma: float, scen0: int, n: int, nodes: np.ndarray, k: int) -> np.ndarray:
        """Noise of shape [n, len(nodes), k] for scenarios scen0..scen0+n-1."""
        out = np.empty((n, len(nodes), k))
        cid = _channel_id(channel)
        b0, b1 = scen0 // BLOCK, (scen0 + n - 1) // BLOCK
        for b in range(b0, b1 + 1):
            lo, hi = max(scen0, b * BLOCK), min(scen0 + n, (b + 1) * BLOCK)
            for jj, j in enumerate(nodes):
                g = np.random.default_rng([self.seed, self.stream, cid, b, int(j)])
                block = g.normal(0.0, sigma, (BLOCK, k))
                out[lo - scen0:hi - scen0, jj, :] = block[lo - b * BLOCK:hi - b * BLOCK]
        return out


    def normal_pairs(self, channel: str, sigma: float, scen: np.ndarray, nodes: np.ndarray, k: int) -> np.ndarray:
        """Noise [P, k] for pairs (scenario scen[p], node nodes[p]): the same values
        normal() would give for those cells, drawn only for the requested pairs."""
        out = np.empty((len(scen), k))
        cid = _channel_id(channel)
        blocks = scen // BLOCK
        order = np.lexsort((nodes, blocks))
        keys = np.stack([blocks[order], nodes[order]], axis=1)
        starts = np.r_[0, np.flatnonzero(np.any(np.diff(keys, axis=0) != 0, axis=1)) + 1, len(order)]
        for a, b in zip(starts[:-1], starts[1:]):
            idx = order[a:b]
            blk, j = int(keys[a, 0]), int(keys[a, 1])
            g = np.random.default_rng([self.seed, self.stream, cid, blk, j])
            block = g.normal(0.0, sigma, (BLOCK, k))
            out[idx] = block[scen[idx] - blk * BLOCK]
        return out


def scenario_rng(seed: int, stream: int = 0) -> np.random.Generator:
    return np.random.default_rng([int(seed), int(stream), 0x5CE9A])
