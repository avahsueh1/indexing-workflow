"""Operator review of candidate notes, separate from the answering agent's tools."""
from datetime import datetime, timezone
import json
import secrets
from .mail import digest


def fingerprint(row):
    return digest(json.dumps({k: row[k] for k in ("id", "scope", "note", "citations", "revision")}, sort_keys=True))


class MemoryReview:
    def _init_memory_review(self):
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS note_reviews(
          note_id TEXT PRIMARY KEY,scope TEXT,revision INTEGER,fingerprint TEXT,
          decision TEXT,reviewer TEXT,reviewer_kind TEXT,rationale TEXT,reviewed_at TEXT);
        CREATE TABLE IF NOT EXISTS note_review_sessions(
          token TEXT PRIMARY KEY,note_id TEXT,scope TEXT,revision INTEGER,fingerprint TEXT,created TEXT);
        CREATE TABLE IF NOT EXISTS note_review_audit(
          id INTEGER PRIMARY KEY, note_id TEXT,scope TEXT,revision INTEGER,fingerprint TEXT,
          decision TEXT,reviewer TEXT,reviewer_kind TEXT,rationale TEXT,reviewed_at TEXT);
        """)
        with self.db:
            if not self.db.execute("SELECT 1 FROM meta WHERE key='memory_review_v1'").fetchone():
                # Old cached packets can contain unreviewed notes. Existing notes become pending.
                self.db.execute("DELETE FROM query_cache")
                self.db.execute("INSERT INTO meta VALUES ('memory_review_v1','1')")

    def review_state(self, row):
        review = self.db.execute("SELECT * FROM note_reviews WHERE note_id=? AND scope=?",
                                 (row["id"], row["scope"])).fetchone()
        if row["revision"] != self.revision(row["scope"]):
            return {"decision": "stale"}
        if not review or review["fingerprint"] != fingerprint(row):
            return {"decision": "pending"}
        return {k: review[k] for k in ("decision", "reviewer", "reviewer_kind", "rationale", "reviewed_at")}

    def pending_notes(self, scope="default", limit=50):
        if not 1 <= limit <= 200:
            raise ValueError("Use a review queue limit of 1-200")
        # Include rejected/current notes so operators can inspect or reconsider them.
        rows = self.db.execute("SELECT * FROM notes WHERE scope=? AND revision=? ORDER BY created DESC LIMIT ?",
                               (scope, self.revision(scope), limit))
        return [{"id": r["id"], "note": r["note"], "review": self.review_state(r)} for r in rows]

    def note_for_review(self, note_id, scope="default"):
        row = self.db.execute("SELECT * FROM notes WHERE id=? AND scope=?", (note_id, scope)).fetchone()
        if not row or row["revision"] != self.revision(scope):
            raise ValueError("Note missing, outside scope, or stale")
        citations = json.loads(row["citations"])
        if not citations or not all(self.valid_citation(c, scope) for c in citations):
            raise ValueError("Note has invalid source citations")
        sources = []
        for cite in citations:
            if cite.get("citation_type") == "media":
                # Text notes need reviewable extracted text; do not silently approve a preview.
                raise ValueError("Review a note with text evidence citations; media-only citations need external inspection")
            evidence = self.open(cite["unit_id"], scope, cite["quote_start"], cite["quote_end"] - cite["quote_start"])
            if evidence.get("citation") != cite:
                raise ValueError("Reopened excerpt does not match the saved citation")
            sources.append(evidence)
        token = secrets.token_urlsafe(32)
        with self.db:
            self.db.execute("DELETE FROM note_review_sessions WHERE note_id=? AND scope=?", (note_id, scope))
            self.db.execute("INSERT INTO note_review_sessions VALUES (?,?,?,?,?,?)",
                (token, note_id, scope, row["revision"], fingerprint(row), datetime.now(timezone.utc).isoformat()))
        return {"note_id": note_id, "note": row["note"], "scope": scope, "revision": row["revision"],
                "review": self.review_state(row), "sources": sources, "review_token": token,
                "instruction": "Inspect every claim, identities, dates and conflicts. Approve only what the excerpts support. Approval records a review decision, not guaranteed truth."}

    def review_note(self, note_id, decision, reviewer, reviewer_kind, rationale, review_token, scope="default"):
        if decision not in {"approved", "rejected"} or reviewer_kind not in {"human", "assistant"}:
            raise ValueError("Use approved/rejected and human/assistant reviewer kind")
        if not isinstance(reviewer, str) or not 1 <= len(reviewer.strip()) <= 200:
            raise ValueError("Name the reviewer")
        if not isinstance(rationale, str) or not 10 <= len(rationale.strip()) <= 2000:
            raise ValueError("Record a substantive evidence-review rationale (10-2000 characters)")
        with self.db:
            if not self.db.in_transaction:
                self.db.execute("BEGIN IMMEDIATE")
            ticket = self.db.execute("SELECT * FROM note_review_sessions WHERE token=? AND note_id=? AND scope=?",
                                     (review_token, note_id, scope)).fetchone()
            row = self.db.execute("SELECT * FROM notes WHERE id=? AND scope=?", (note_id, scope)).fetchone()
            if not ticket or not row or ticket["revision"] != self.revision(scope) or ticket["fingerprint"] != fingerprint(row):
                raise ValueError("Reopen the current note and its sources before reviewing")
            if not all(self.valid_citation(c, scope) for c in json.loads(row["citations"])):
                raise ValueError("Source citations changed during review")
            values = (note_id, scope, row["revision"], fingerprint(row), decision, reviewer.strip(), reviewer_kind,
                      rationale.strip(), datetime.now(timezone.utc).isoformat())
            self.db.execute("INSERT OR REPLACE INTO note_reviews VALUES (?,?,?,?,?,?,?,?,?)", values)
            self.db.execute("INSERT INTO note_review_audit(note_id,scope,revision,fingerprint,decision,reviewer,reviewer_kind,rationale,reviewed_at) VALUES (?,?,?,?,?,?,?,?,?)", values)
            self.db.execute("DELETE FROM note_review_sessions WHERE note_id=? AND scope=?", (note_id, scope))
            self.db.execute("DELETE FROM query_cache WHERE scope=?", (scope,))
        return {"id": note_id, "review": self.review_state(row), "revision": row["revision"],
                "semantic_verification": "reviewer_judgment_not_guaranteed_truth"}
