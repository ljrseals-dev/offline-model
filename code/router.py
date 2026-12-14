"""genius-brain: pure advisory gear router + sensitivity map."""
from dataclasses import dataclass
from enum import Enum


class Gear(str, Enum):
    LOW = "low"; HIGH = "high"; MAX = "max"


class RiskClass(str, Enum):
    EXTRACTION = "extraction"; FORMATTING = "formatting"; REASONING = "reasoning"
    SECURITY = "security"; POLICY = "policy"; CROSS_REPO_REFACTOR = "cross_repo_refactor"


PROFILES = {Gear.LOW: (1024, 0.2, 0.9), Gear.HIGH: (4096, 0.4, 0.95), Gear.MAX: (8192, 0.6, 0.95)}
HIGH_RISK = {RiskClass.SECURITY, RiskClass.POLICY, RiskClass.CROSS_REPO_REFACTOR}
LIGHT = {RiskClass.EXTRACTION, RiskClass.FORMATTING}


@dataclass(frozen=True)
class GearDecision:
    gear: Gear; rationale: str; max_tokens: int; temperature: float; top_p: float; budget_risk: bool


def route_task(risk: RiskClass, token_budget: int, sensitivity_delta: float | None = None) -> GearDecision:
    risky = False
    if risk in HIGH_RISK:
        gear, why = Gear.MAX, f"risk_class={risk.value} requires max"
    elif sensitivity_delta is not None and sensitivity_delta >= 0.30:
        gear, why = Gear.MAX, f"very gear-sensitive (delta={sensitivity_delta:.2f})"
    elif sensitivity_delta is not None and sensitivity_delta >= 0.15:
        gear, why = Gear.HIGH, f"gear-sensitive (delta={sensitivity_delta:.2f})"
    elif sensitivity_delta is not None and sensitivity_delta < 0.05:
        gear, why = Gear.LOW, f"gear-insensitive (delta={sensitivity_delta:.2f})"
    elif risk in LIGHT and token_budget < 4000:
        gear, why = Gear.LOW, "light task under tight budget"
    elif risk is RiskClass.REASONING and token_budget < 4000:
        gear, why, risky = Gear.LOW, "reasoning under tight budget", True
    else:
        gear, why = Gear.HIGH, "default high"
    mt, temp, top_p = PROFILES[gear]
    if mt > token_budget:
        mt, risky, why = token_budget, True, why + f"; clamped to budget={token_budget}"
    return GearDecision(gear, why, mt, temp, top_p, risky)


class SensitivityMap:
    """Paired-run quality scores per task-feature key; JSON-serializable."""
    def __init__(self, min_pairs: int = 3):
        self.min_pairs, self.h = min_pairs, {}

    def record_pair(self, key: str, low: float, mx: float) -> None:
        self.h.setdefault(key, []).append((float(low), float(mx)))

    def predict(self, key: str) -> float | None:
        p = self.h.get(key, [])
        return sum(m - l for l, m in p) / len(p) if len(p) >= self.min_pairs else None

    def to_snapshot(self) -> dict:
        return {"min_pairs": self.min_pairs,
                "entries": {k: {"low": [l for l, _ in p], "max": [m for _, m in p]} for k, p in self.h.items()}}

    @classmethod
    def from_snapshot(cls, data: dict) -> "SensitivityMap":
        sm = cls(int(data.get("min_pairs", 3)))
        for k, v in data.get("entries", {}).items():
            lo, mx = v["low"], v["max"]
            if len(lo) != len(mx) or not all(0.0 <= x <= 1.0 for x in lo + mx):
                raise ValueError(f"invalid entry {k!r}: unequal lengths or scores outside [0,1]")
            for l, m in zip(lo, mx):
                sm.record_pair(k, l, m)
        return sm
