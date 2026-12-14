"""5-Senses fact memory: SQLite + truth-status lifecycle."""
import hashlib, json, sqlite3, time

STATUSES = ("OBSERVED", "CANDIDATE", "VALIDATED", "REJECTED", "APPROVED")
USABLE = {"VALIDATED", "APPROVED"}
ALLOWED = {
    "OBSERVED": {"CANDIDATE", "REJECTED"},
    "CANDIDATE": {"VALIDATED", "REJECTED"},
    "VALIDATED": {"APPROVED", "REJECTED"},
    "APPROVED": set(),
    "REJECTED": set(),
}


class ExpertMemory:
    def __init__(self, path: str = ":memory:"):
        self.db = sqlite3.connect(path)
        self.db.executescript(
            """CREATE TABLE IF NOT EXISTS facts(
                 fact_id TEXT PRIMARY KEY, content TEXT NOT NULL,
                 truth_status TEXT NOT NULL CHECK(truth_status IN
                   ('OBSERVED','CANDIDATE','VALIDATED','REJECTED','APPROVED')),
                 evidence_chain TEXT NOT NULL DEFAULT '[]',
                 asserted_by TEXT NOT NULL, confidence REAL NOT NULL);
               CREATE VIRTUAL TABLE IF NOT EXISTS facts_fts USING fts5(content);"""
        )

    def add(self, content: str, asserted_by: str, confidence: float = 0.5,
            status: str = "CANDIDATE") -> str:
        fid = hashlib.sha256(f"{content}|{time.time_ns()}".encode()).hexdigest()
        with self.db:
            cur = self.db.execute(
                "INSERT INTO facts VALUES(?,?,?,?,?,?)",
                (fid, content, status, "[]", asserted_by, confidence))
            self.db.execute("INSERT INTO facts_fts(rowid, content) VALUES(?,?)",
                            (cur.lastrowid, content))
        return fid

    def promote(self, fact_id: str, new_status: str, source: str, evidence_hash: str):
        row = self.db.execute("SELECT truth_status, evidence_chain FROM facts WHERE fact_id=?",
                              (fact_id,)).fetchone()
        if row is None:
            raise KeyError(fact_id)
        if new_status not in ALLOWED[row[0]]:
            raise ValueError(f"illegal transition {row[0]} -> {new_status}")
        chain = json.loads(row[1])
        chain.append({"source": source, "hash": evidence_hash, "ts": time.time()})
        with self.db:
            self.db.execute("UPDATE facts SET truth_status=?, evidence_chain=? WHERE fact_id=?",
                            (new_status, json.dumps(chain), fact_id))

    def query_facts(self, text: str, min_truth_status: str = "VALIDATED"):
        if min_truth_status != "VALIDATED":
            raise ValueError("only VALIDATED-or-better facts may be used as context")
        # quote the query so user text cannot inject FTS operators
        q = '"' + text.replace('"', '""') + '"'
        rows = self.db.execute(
            """SELECT f.fact_id, f.content, f.truth_status FROM facts f
               JOIN facts_fts ON facts_fts.rowid = f.rowid
               WHERE facts_fts MATCH ? AND f.truth_status IN ('VALIDATED','APPROVED')""",
            (q,)).fetchall()
        return [dict(fact_id=r[0], content=r[1], truth_status=r[2]) for r in rows]
