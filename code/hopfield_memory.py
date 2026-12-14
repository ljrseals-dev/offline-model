"""5-Senses episodic memory: Hopfield associative index (bipolar patterns)."""
import numpy as np


class HopfieldMemory:
    def __init__(self, dim: int):
        self.dim = dim
        self.patterns: list[np.ndarray] = []
        self.W = np.zeros((dim, dim))

    def store(self, pattern: np.ndarray) -> None:
        p = np.where(np.asarray(pattern) >= 0, 1, -1)
        if p.shape != (self.dim,):
            raise ValueError("pattern has wrong dimension")
        self.patterns.append(p)
        self.W += np.outer(p, p)
        np.fill_diagonal(self.W, 0)

    def recall(self, query: np.ndarray, steps: int = 20) -> np.ndarray:
        s = np.where(np.asarray(query) >= 0, 1, -1)
        for _ in range(steps):
            nxt = np.where(self.W @ s >= 0, 1, -1)
            if np.array_equal(nxt, s):
                break
            s = nxt
        return s

    def energy(self, state: np.ndarray) -> float:
        return float(-0.5 * state @ self.W @ state)

    def match(self, query: np.ndarray):
        """Return (index, state) if recall lands on a stored pattern, else (None, state)."""
        s = self.recall(query)
        for i, p in enumerate(self.patterns):
            if np.array_equal(s, p):
                return i, s
        return None, s
