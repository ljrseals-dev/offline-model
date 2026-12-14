import json, sys, os, io
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import numpy as np, pytest
from hopfield_memory import HopfieldMemory
from expert_memory import ExpertMemory
import stackalign_gate as sg
from router import route_task, RiskClass, Gear, SensitivityMap
from ledger import Ledger, redact
from llamacpp_provider import LlamaCppProvider, ProviderError


def test_hopfield_recovers_corrupted():
    rng = np.random.default_rng(0)
    m = HopfieldMemory(400)
    ps = [rng.choice([-1, 1], 400) for _ in range(3)]
    for p in ps: m.store(p)
    q = ps[1].copy(); q[rng.choice(400, 80, replace=False)] *= -1   # 20% flipped
    i, s = m.match(q)
    assert i == 1 and np.array_equal(s, ps[1])


def test_truth_status_boundary():
    mem = ExpertMemory()
    fid = mem.add("the database password is stored in plaintext", "agent")
    assert mem.query_facts("password") == []
    mem.promote(fid, "VALIDATED", "gate", "abc")
    assert len(mem.query_facts("password")) == 1
    with pytest.raises(ValueError): mem.promote(fid, "CANDIDATE", "x", "y")
    mem.promote(fid, "REJECTED", "x", "y")
    assert mem.query_facts("password") == []


def test_gate_fail_closed(tmp_path):
    log = str(tmp_path / "a.log")
    assert sg.run(["rm", "-rf", "/"], log)[0] == "REJECT"
    assert sg.run(["python3x", "a.py"], log)[0] == "REJECT"      # no substring match
    assert sg.run(["python3", "a.py"], log)[0] == "PASS"
    boom = lambda a, t: (_ for _ in ()).throw(TimeoutError("slow"))
    assert sg.run(["python3", "a.py"], log, runner=boom, audit_only=False)[0] == "REJECT"
    with pytest.raises(sg.GateReject): sg.check_source("import os; os.system('x')")
    with pytest.raises(sg.GateReject): sg.check_source("def (:")


def test_router():
    assert route_task(RiskClass.SECURITY, 8000).gear is Gear.MAX
    assert route_task(RiskClass.EXTRACTION, 2000).gear is Gear.LOW
    d = route_task(RiskClass.REASONING, 2000)
    assert d.max_tokens == 1024 and d.budget_risk
    assert route_task(RiskClass.REASONING, 8000, 0.2).gear is Gear.HIGH
    sm = SensitivityMap()
    for _ in range(2): sm.record_pair("k", 0.5, 0.9)
    assert sm.predict("k") is None
    sm.record_pair("k", 0.5, 0.9)
    assert sm.predict("k") == pytest.approx(0.4)


def test_ledger_chain_and_tamper(tmp_path):
    p = str(tmp_path / "l.jsonl")
    L = Ledger(p)
    for e in ("route_advice", "attempt_outcome", "task_summary"):
        L.append(e, "t1", api_key="sk-123", max_tokens=5, note="password=hunter2")
    assert L.verify() == (True, None)
    assert L.records[0]["payload"]["api_key"] == "[REDACTED]"
    assert L.records[0]["payload"]["max_tokens"] == 5
    assert "hunter2" not in json.dumps(L.records)
    lines = open(p).read().splitlines()
    rec = json.loads(lines[1]); rec["event"] = "forged"; lines[1] = json.dumps(rec)
    open(p, "w").write("\n".join(lines) + "\n")
    with pytest.raises(RuntimeError, match="record 1"): Ledger(p)


def test_provider_maps_errors():
    d = route_task(RiskClass.REASONING, 8000)
    class R(io.BytesIO):
        def __enter__(self): return self
        def __exit__(self, *a): pass
    ok = lambda req, timeout: R(json.dumps({"choices": [{"message": {"content": "hi"}}],
                                            "usage": {"completion_tokens": 3}}).encode())
    assert LlamaCppProvider(opener=ok).complete("x", d) == ("hi", 3)
    def down(req, timeout): raise ConnectionRefusedError("no server")
    with pytest.raises(ProviderError) as e: LlamaCppProvider(opener=down).complete("x", d)
    assert e.value.kind == "connection"
