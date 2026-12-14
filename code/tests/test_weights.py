import sys, os, hashlib
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import pytest
from weights_provenance import hash_file, verify_weights, parse_action
from router import SensitivityMap
from ledger import Ledger


def test_hash_and_verify(tmp_path):
    p = tmp_path / "m.gguf"; p.write_bytes(b"x" * 3_000_000)
    h = hashlib.sha256(b"x" * 3_000_000).hexdigest()
    assert hash_file(str(p)) == h
    verify_weights(str(p), h)
    with pytest.raises(RuntimeError): verify_weights(str(p), "0" * 64)
    L = Ledger(str(tmp_path / "l.jsonl")); L.append("session_start", "global", model_sha256=h)
    assert L.records[0]["payload"]["model_sha256"] == h


def test_parse_action():
    assert parse_action('{"action":"refactor","confidence":0.85,"weight":0.9}')["action"] == "refactor"
    for bad in ['{"action":"x","confidence":0.1,"weight":0.5}', '{"action":"x","confidence":true,"weight":1}',
                '{"action":"x","confidence":2,"weight":1}', '{"action":"x"}', 'not json', '[1]',
                '{"action":"x","confidence":0.9,"weight":0.9,"extra":1}']:
        with pytest.raises(ValueError): parse_action(bad)


def test_snapshot_roundtrip():
    sm = SensitivityMap()
    for l, m in [(0.55, 0.9), (0.6, 0.92), (0.52, 0.88)]: sm.record_pair("k", l, m)
    sm2 = SensitivityMap.from_snapshot(sm.to_snapshot())
    assert sm2.predict("k") == pytest.approx(sm.predict("k"))
    with pytest.raises(ValueError): SensitivityMap.from_snapshot({"entries": {"k": {"low": [0.1], "max": [1.5]}}})
    with pytest.raises(ValueError): SensitivityMap.from_snapshot({"entries": {"k": {"low": [0.1], "max": []}}})
