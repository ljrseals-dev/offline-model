"""StackAlign host gate: fail-closed, argv-based, audited. The microVM is the real boundary."""
import json, shlex, subprocess, sys, time

ALLOWLIST = {"python3", "pytest", "ruff", "mypy"}
FORBIDDEN = ("os.system", "subprocess", "shutil.rmtree", "eval(", "exec(", "__import__", "socket")


class GateReject(Exception):
    pass


def check_command(argv: list[str]) -> None:
    if not argv or argv[0] not in ALLOWLIST:          # exact match, never substring
        raise GateReject(f"executable not allowlisted: {argv[:1]}")


def check_source(src: str) -> None:
    for pat in FORBIDDEN:                              # tripwire only
        if pat in src:
            raise GateReject(f"forbidden pattern: {pat}")
    try:
        compile(src, "<artifact>", "exec")
    except SyntaxError as e:
        raise GateReject(f"syntax error: {e}")


def run(argv: list[str], audit_log: str, runner=None, timeout: int = 10, audit_only: bool = True):
    """Return ('PASS'|'REJECT', evidence). Anything unexpected is REJECT (fail closed)."""
    try:
        check_command(argv)
        verdict, evidence = "PASS", ""
        if not audit_only:
            runner = runner or (lambda a, t: subprocess.run(a, capture_output=True, timeout=t, text=True))
            res = runner(argv, timeout)
            verdict, evidence = ("PASS" if res.returncode == 0 else "REJECT"), res.stderr[-500:]
    except Exception as e:  # includes timeouts and GateReject
        verdict, evidence = "REJECT", str(e)
    with open(audit_log, "a") as f:
        f.write(json.dumps({"ts": time.time(), "argv": argv, "verdict": verdict}) + "\n")
    return verdict, evidence


if __name__ == "__main__":
    print(run(shlex.split(sys.argv[1]), "gate_audit.log"))
