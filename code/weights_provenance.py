"""Model-weight provenance and strict validation of model-emitted JSON (stdlib only)."""
import hashlib, json, os


def hash_file(path: str, chunk: int = 1 << 20) -> str:
    """Streamed SHA-256 of a weights file (GGUF/safetensors); never loads it whole."""
    h = hashlib.sha256()
    with open(os.path.expanduser(path), "rb") as f:
        for b in iter(lambda: f.read(chunk), b""):
            h.update(b)
    return h.hexdigest()


def verify_weights(path: str, expected_sha256: str) -> None:
    """Fail closed: refuse to serve a model whose hash differs from the pinned value."""
    got = hash_file(path)
    if got != expected_sha256.lower():
        raise RuntimeError(f"weights hash mismatch: expected {expected_sha256}, got {got}")


def parse_action(text: str, min_confidence: float = 0.7) -> dict:
    """Validate a model's JSON action. Raises ValueError (-> gate REJECT) on any deviation."""
    obj = json.loads(text)                       # JSONDecodeError is a ValueError
    if not isinstance(obj, dict) or set(obj) != {"action", "confidence", "weight"}:
        raise ValueError("unexpected keys")
    if not isinstance(obj["action"], str) or not obj["action"]:
        raise ValueError("action must be a non-empty string")
    for k in ("confidence", "weight"):
        v = obj[k]
        if isinstance(v, bool) or not isinstance(v, (int, float)) or not 0.0 <= v <= 1.0:
            raise ValueError(f"{k} must be a number in [0,1]")
    if obj["confidence"] < min_confidence:
        raise ValueError("low confidence")
    return obj
