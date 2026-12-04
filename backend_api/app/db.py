"""Persistance SQLite via le module standard `sqlite3` (aucune dependance).

Toute la couche SQL est isolee dans `Repository` : migrer vers PostgreSQL revient a
reecrire cette seule classe.
"""
from __future__ import annotations

import json
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterator, Optional

SCHEMA = """
CREATE TABLE IF NOT EXISTS sessions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    started_at TEXT NOT NULL, ended_at TEXT,
    source_type TEXT NOT NULL, source_name TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'running', error TEXT,
    duration_s REAL DEFAULT 0, avg_score REAL, person_count INTEGER DEFAULT 0,
    alert_count INTEGER DEFAULT 0, sitting_s REAL DEFAULT 0, standing_s REAL DEFAULT 0,
    idle_s REAL DEFAULT 0, active_s REAL DEFAULT 0, label_seconds TEXT DEFAULT '{}',
    consent_recording INTEGER DEFAULT 0, recording_path TEXT
);
CREATE TABLE IF NOT EXISTS persons (
    session_id INTEGER NOT NULL REFERENCES sessions(id) ON DELETE CASCADE,
    track_id INTEGER NOT NULL, avg_score REAL, label_seconds TEXT,
    sitting_s REAL, standing_s REAL, idle_s REAL, active_s REAL, tracked_s REAL,
    max_continuous_sitting_s REAL, alert_count INTEGER,
    PRIMARY KEY (session_id, track_id)
);
CREATE TABLE IF NOT EXISTS samples (
    session_id INTEGER NOT NULL REFERENCES sessions(id) ON DELETE CASCADE,
    track_id INTEGER NOT NULL, t REAL NOT NULL, label TEXT, score REAL,
    motion REAL, posture_state TEXT
);
CREATE INDEX IF NOT EXISTS idx_samples_session ON samples(session_id);
CREATE TABLE IF NOT EXISTS events (
    session_id INTEGER NOT NULL REFERENCES sessions(id) ON DELETE CASCADE,
    track_id INTEGER NOT NULL, t REAL NOT NULL, kind TEXT NOT NULL,
    from_value TEXT, to_value TEXT
);
CREATE INDEX IF NOT EXISTS idx_events_session ON events(session_id);
CREATE TABLE IF NOT EXISTS alerts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    session_id INTEGER NOT NULL REFERENCES sessions(id) ON DELETE CASCADE,
    track_id INTEGER NOT NULL, t REAL NOT NULL, rule_id TEXT NOT NULL,
    category TEXT NOT NULL, severity TEXT NOT NULL, title TEXT NOT NULL,
    message TEXT NOT NULL, created_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_alerts_session ON alerts(session_id);
"""

SESSION_COLUMNS = ("id, started_at, ended_at, source_type, source_name, status, error, duration_s, "
                   "avg_score, person_count, alert_count, sitting_s, standing_s, idle_s, active_s, "
                   "label_seconds, consent_recording, recording_path")

# Conseils derives des metriques de session, utilises quand aucune alerte n'a
# encore ete enregistree (rule_id -> categorie, titre, message).
_DERIVED_CATALOG = {
    "posture_quality": (
        "posture", "Posture à améliorer",
        "Une part importante du temps est passée en posture « Attention » ou « Mauvaise ». "
        "Réglez la hauteur de l'écran et du siège et gardez le dos appuyé au dossier."),
    "prolonged_sitting": (
        "break", "Pause recommandée",
        "Vous êtes resté assis longtemps sans interruption. Levez-vous, marchez ou "
        "étirez-vous quelques minutes."),
    "prolonged_idle": (
        "activity", "Peu de mouvement détecté",
        "Très peu de mouvement détecté sur une longue période. Changez de position ou "
        "faites quelques étirements."),
    "low_score": (
        "score", "Score ergonomique faible",
        "Le score ergonomique est resté bas. Corrigez votre posture et pensez à faire "
        "une courte pause."),
}


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _session_dict(row: sqlite3.Row) -> dict:
    d = dict(row)
    d["label_seconds"] = json.loads(d.get("label_seconds") or "{}")
    d["consent_recording"] = bool(d.get("consent_recording"))
    d["has_recording"] = bool(d.get("recording_path"))
    d.pop("recording_path", None)
    return d


class Repository:
    def __init__(self, db_path: Path) -> None:
        self._path = str(db_path)
        with self._conn() as c:
            c.executescript(SCHEMA)

    @contextmanager
    def _conn(self) -> Iterator[sqlite3.Connection]:
        conn = sqlite3.connect(self._path, timeout=10)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    # ---------- ecriture ----------
    def create_session(self, source_type: str, source_name: str, consent_recording: bool) -> int:
        with self._conn() as c:
            cur = c.execute(
                "INSERT INTO sessions (started_at, source_type, source_name, consent_recording) "
                "VALUES (?, ?, ?, ?)", (_now(), source_type, source_name, int(consent_recording)))
            return int(cur.lastrowid)

    def finalize_session(self, session_id: int, summary: dict, status: str,
                         error: Optional[str] = None, recording_path: Optional[str] = None) -> None:
        with self._conn() as c:
            c.execute(
                "UPDATE sessions SET ended_at=?, status=?, error=?, duration_s=?, avg_score=?, "
                "person_count=?, alert_count=?, sitting_s=?, standing_s=?, idle_s=?, active_s=?, "
                "label_seconds=?, recording_path=? WHERE id=?",
                (_now(), status, error, summary["duration_s"], summary["avg_score"],
                 summary["person_count"], summary["alert_count"], summary["sitting_s"],
                 summary["standing_s"], summary["idle_s"], summary["active_s"],
                 json.dumps(summary["label_seconds"]), recording_path, session_id))
            c.executemany(
                "INSERT INTO persons VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                [(session_id, p["track_id"], p["avg_score"], json.dumps(p["label_seconds"]),
                  p["sitting_s"], p["standing_s"], p["idle_s"], p["active_s"], p["tracked_s"],
                  p["max_continuous_sitting_s"], p["alert_count"]) for p in summary["persons"]])
            c.executemany(
                "INSERT INTO samples VALUES (?,?,?,?,?,?,?)",
                [(session_id, s["track_id"], s["t"], s["label"], s["score"], s["motion"],
                  s["posture_state"]) for s in summary["samples"]])
            c.executemany(
                "INSERT INTO events VALUES (?,?,?,?,?,?)",
                [(session_id, e["track_id"], e["t"], e["kind"], e["from_value"], e["to_value"])
                 for e in summary["events"]])
            c.executemany(
                "INSERT INTO alerts (session_id, track_id, t, rule_id, category, severity, title, "
                "message, created_at) VALUES (?,?,?,?,?,?,?,?,?)",
                [(session_id, a["track_id"], a["t"], a["rule_id"], a["category"], a["severity"],
                  a["title"], a["message"], _now()) for a in summary["alerts"]])

    def mark_interrupted_sessions(self) -> int:
        """Sessions restees 'running' apres un arret brutal du serveur."""
        with self._conn() as c:
            cur = c.execute("UPDATE sessions SET status='interrupted', ended_at=? "
                            "WHERE status='running'", (_now(),))
            return cur.rowcount

    def delete_session(self, session_id: int) -> Optional[str]:
        with self._conn() as c:
            row = c.execute("SELECT recording_path FROM sessions WHERE id=?", (session_id,)).fetchone()
            if row is None:
                return None
            c.execute("DELETE FROM sessions WHERE id=?", (session_id,))
            return row["recording_path"] or ""

    # ---------- lecture ----------
    def list_sessions(self) -> list[dict]:
        with self._conn() as c:
            rows = c.execute(f"SELECT {SESSION_COLUMNS} FROM sessions ORDER BY id DESC").fetchall()
        return [_session_dict(r) for r in rows]

    def get_session(self, session_id: int) -> Optional[dict]:
        with self._conn() as c:
            row = c.execute(f"SELECT {SESSION_COLUMNS} FROM sessions WHERE id=?", (session_id,)).fetchone()
            if row is None:
                return None
            detail = _session_dict(row)
            detail["persons"] = [
                {**dict(p), "label_seconds": json.loads(p["label_seconds"] or "{}")}
                for p in c.execute("SELECT * FROM persons WHERE session_id=? ORDER BY track_id",
                                   (session_id,))]
            detail["timeline"] = [dict(s) for s in c.execute(
                "SELECT track_id, t, label, score, motion, posture_state FROM samples "
                "WHERE session_id=? ORDER BY t", (session_id,))]
            detail["events"] = [dict(e) for e in c.execute(
                "SELECT track_id, t, kind, from_value, to_value FROM events WHERE session_id=? ORDER BY t",
                (session_id,))]
            detail["alerts"] = [dict(a) for a in c.execute(
                "SELECT id, track_id, t, rule_id, category, severity, title, message, created_at "
                "FROM alerts WHERE session_id=? ORDER BY t", (session_id,))]
        return detail

    def recording_path(self, session_id: int) -> Optional[str]:
        with self._conn() as c:
            row = c.execute("SELECT recording_path FROM sessions WHERE id=?", (session_id,)).fetchone()
        return row["recording_path"] if row else None

    def overview(self, trend_limit: int = 30) -> dict:
        sessions = [s for s in self.list_sessions() if s["status"] != "running"]
        weighted = [(s["avg_score"], s["duration_s"]) for s in sessions if s["avg_score"] is not None]
        wsum = sum(d for _, d in weighted)
        avg = (sum(a * d for a, d in weighted) / wsum) if wsum > 0 else (
            sum(a for a, _ in weighted) / len(weighted) if weighted else None)
        distribution: dict[str, float] = {}
        for s in sessions:
            for k, v in s["label_seconds"].items():
                distribution[k] = distribution.get(k, 0.0) + v
        recent = list(reversed(sessions[:trend_limit]))  # ordre chronologique
        posture_trend = []
        for s in recent:
            ls = s["label_seconds"]
            known = sum(ls.get(k, 0) for k in ("correct", "warning", "bad"))
            posture_trend.append({
                "session_id": s["id"], "started_at": s["started_at"],
                **{f"{k}_pct": round(100 * ls.get(k, 0) / known, 1) if known > 0 else 0
                   for k in ("correct", "warning", "bad")}})
        return {
            "sessions_count": len(sessions),
            "avg_score": None if avg is None else round(avg, 1),
            "total_active_s": round(sum(s["active_s"] for s in sessions), 1),
            "total_alerts": sum(s["alert_count"] for s in sessions),
            "posture_distribution": {k: round(v, 1) for k, v in distribution.items()},
            "score_trend": [{"session_id": s["id"], "started_at": s["started_at"],
                             "avg_score": s["avg_score"]} for s in recent if s["avg_score"] is not None],
            "posture_trend": posture_trend,
        }

    def recommendations_overview(self, history_limit: int = 200) -> dict:
        with self._conn() as c:
            by_rule = [dict(r) for r in c.execute(
                "SELECT rule_id, category, title, message, COUNT(*) AS count, "
                "MAX(created_at) AS last_at, "
                "MAX(CASE severity WHEN 'critical' THEN 3 WHEN 'warning' THEN 2 ELSE 1 END) AS sev "
                "FROM alerts GROUP BY rule_id ORDER BY count DESC")]
            history = [dict(r) for r in c.execute(
                "SELECT id, session_id, track_id, t, rule_id, category, severity, title, message, "
                "created_at FROM alerts ORDER BY id DESC LIMIT ?", (history_limit,))]
        names = {3: "critical", 2: "warning", 1: "info"}
        for r in by_rule:
            r["severity"] = names[r.pop("sev")]
        if by_rule:
            return {"by_rule": by_rule, "history": history}
        # Aucune alerte enregistree : on derive les conseils a partir des metriques
        # de session reellement analysees (posture, score, sedentarite, immobilite).
        return self._derived_recommendations(history_limit)

    def _derived_recommendations(self, history_limit: int) -> dict:
        """Construit des recommandations a partir des sessions analysees.

        Utilise les metriques par personne (posture, score, assise continue) et,
        a defaut, les metriques de session. Meme forme de reponse que l'agregation
        des alertes pour que l'interface reste inchangee.
        """
        with self._conn() as c:
            persons = [dict(r) for r in c.execute(
                "SELECT p.session_id, p.track_id, p.avg_score, p.label_seconds, p.idle_s, "
                "p.active_s, p.tracked_s, p.max_continuous_sitting_s, s.started_at "
                "FROM persons p JOIN sessions s ON s.id = p.session_id "
                "WHERE s.status != 'running' ORDER BY s.id DESC")]
            sessions = [dict(r) for r in c.execute(
                "SELECT id AS session_id, avg_score, label_seconds, sitting_s, idle_s, active_s, "
                "duration_s, COALESCE(ended_at, started_at) AS started_at "
                "FROM sessions WHERE status != 'running' ORDER BY id DESC")]

        observations: list[dict] = []
        for p in persons:
            observations.append({
                "session_id": p["session_id"], "track_id": p["track_id"],
                "started_at": p["started_at"], "score": p["avg_score"],
                "labels": json.loads(p["label_seconds"] or "{}"),
                "tracked_s": p["tracked_s"] or 0.0, "idle_s": p["idle_s"] or 0.0,
                "active_s": p["active_s"] or 0.0, "sitting_s": 0.0,
                "continuous_s": p["max_continuous_sitting_s"] or 0.0,
            })
        if not observations:
            for s in sessions:
                observations.append({
                    "session_id": s["session_id"], "track_id": 0,
                    "started_at": s["started_at"], "score": s["avg_score"],
                    "labels": json.loads(s["label_seconds"] or "{}"),
                    "tracked_s": s["duration_s"] or 0.0, "idle_s": s["idle_s"] or 0.0,
                    "active_s": s["active_s"] or 0.0, "sitting_s": s["sitting_s"] or 0.0,
                    "continuous_s": 0.0,
                })

        pause_threshold = 2700.0   # recommendations.pause_after_minutes (45 min)
        low_score_threshold = 50.0  # recommendations.low_score_threshold
        idle_min_seconds = 120.0    # activity.idle_min_seconds
        ranks = {"info": 1, "warning": 2, "critical": 3}

        agg: dict[str, dict] = {}
        history: list[dict] = []
        counter = 0

        def record(rule_id: str, severity: str, obs: dict, t: float) -> None:
            nonlocal counter
            cat, title, message = _DERIVED_CATALOG[rule_id]
            entry = agg.get(rule_id)
            if entry is None:
                entry = {"rule_id": rule_id, "category": cat, "title": title,
                         "message": message, "count": 0, "last_at": obs["started_at"],
                         "severity": severity}
                agg[rule_id] = entry
            entry["count"] += 1
            if obs["started_at"] and (not entry["last_at"] or obs["started_at"] > entry["last_at"]):
                entry["last_at"] = obs["started_at"]
            if ranks[severity] > ranks[entry["severity"]]:
                entry["severity"] = severity
            counter += 1
            history.append({
                "id": -counter, "session_id": obs["session_id"], "track_id": obs["track_id"],
                "t": round(t, 1), "rule_id": rule_id, "category": cat, "severity": severity,
                "title": title, "message": message, "created_at": obs["started_at"],
            })

        for o in observations:
            labels = o["labels"]
            known = sum(labels.get(k, 0.0) for k in ("correct", "warning", "bad"))
            bad = labels.get("bad", 0.0)
            tracked = o["tracked_s"] or (o["sitting_s"] + o["idle_s"] + o["active_s"])
            # Sedentarite : assise continue (personne) ou assise cumulee (session)
            if (o["continuous_s"] or o["sitting_s"]) >= pause_threshold:
                record("prolonged_sitting", "warning", o, o["continuous_s"] or o["sitting_s"])
            # Score ergonomique
            score = o["score"]
            if score is not None and score < low_score_threshold:
                record("low_score", "critical" if score < 30 else "warning", o, tracked)
            # Qualite posturale (Attention + Mauvaise)
            if known > 0:
                bad_frac = bad / known
                issue_frac = (bad + labels.get("warning", 0.0)) / known
                if bad_frac >= 0.25 or issue_frac >= 0.5:
                    record("posture_quality", "warning" if bad_frac >= 0.25 else "info", o, tracked)
            # Immobilite prolongee
            if tracked >= idle_min_seconds and o["idle_s"] / tracked >= 0.6:
                record("prolonged_idle", "info", o, tracked)

        by_rule = sorted(agg.values(), key=lambda r: r["count"], reverse=True)
        return {"by_rule": by_rule, "history": history[:history_limit]}
