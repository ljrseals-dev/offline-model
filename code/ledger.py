"""Hash-chained provenance ledger (JSONL) with redaction and verification."""
import hashlib, json, re
from datetime import datetime, timezone

GENESIS = "0" * 64
SAFE = {"max_tokens", "token_spend", "prompt_tokens", "completion_tokens"}
SECRET_KEY = re.compile(r"api[_-]?key|token|secret|password|auth", re.I)
SECRET_TXT = re.compile(r"(?i)(api[_-]?key|token|secret|password)\s*[:=]\s*\S+")


def canonical(o) -> str:
    return json.dumps(o, sort_keys=True, separators=(",", ":"), allow_nan=False)


def redact(o):
    if isinstance(o, dict):
        return {k: ("[REDACTED]" if k.lower() not in SAFE and SECRET_KEY.search(k) else redact(v))
                for k, v in o.items()}
    if isinstance(o, list):
        return [redact(v) for v in o]
    if isinstance(o, str):
        return SECRET_TXT.sub(r"\1=[REDACTED]", o)
    return o


class Ledger:
    def __init__(self, path: str):
        self.path, self.records = path, []
        try:
            with open(path) as f:
                self.records = [json.loads(l) for l in f if l.strip()]
        except FileNotFoundError:
            pass
        ok, bad = self.verify()
        if not ok:
            raise RuntimeError(f"TAMPER DETECTED at record {bad}")

    @staticmethod
    def _hash(rec: dict) -> str:
        return hashlib.sha256(canonical({k: v for k, v in rec.items() if k != "sha256"}).encode()).hexdigest()

    def append(self, event: str, task_id: str, **payload) -> dict:
        rec = {"index": len(self.records),
               "prev_hash": self.records[-1]["sha256"] if self.records else GENESIS,
               "timestamp": datetime.now(timezone.utc).isoformat(),
               "event": event, "task_id": task_id, "payload": redact(payload)}
        rec["sha256"] = self._hash(rec)
        self.records.append(rec)
        with open(self.path, "a") as f:
            f.write(json.dumps(rec) + "\n")
        return rec

    def verify(self):
        prev = GENESIS
        for i, r in enumerate(self.records):
            if r["index"] != i or r["prev_hash"] != prev or r["sha256"] != self._hash(r):
                return False, i
            prev = r["sha256"]
        return True, None

    @property
    def head(self) -> str:
        return self.records[-1]["sha256"] if self.records else GENESIS
