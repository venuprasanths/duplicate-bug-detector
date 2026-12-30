"""
BugGroup — Duplicate Bug Report Detection System (backend).

Run locally:   uvicorn backend.main:app --reload --port 8000
Run in Docker: see Dockerfile (same command, host 0.0.0.0, port 8000)
"""

from datetime import datetime
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from backend.database import get_connection, init_db, reset_db, row_to_dict
from backend.similarity import similarity_scores, verdict_for

BASE_DIR = Path(__file__).resolve().parent.parent
FRONTEND_DIR = BASE_DIR / "frontend"

app = FastAPI(title="BugGroup — Duplicate Bug Report Detection")
init_db()


class BugCreate(BaseModel):
    title: str = Field(min_length=3, max_length=160)
    description: str = Field(min_length=5, max_length=2000)
    module: str = "Other"
    severity: str = "Medium"
    reporter: str = ""


class StatusUpdate(BaseModel):
    status: str


class CheckRequest(BaseModel):
    title: str = ""
    description: str = ""


# ---------------------------------------------------------------- frontend
@app.get("/")
def home():
    return FileResponse(FRONTEND_DIR / "index.html")


app.mount("/static", StaticFiles(directory=FRONTEND_DIR), name="static")


# -------------------------------------------------------------------- API
@app.get("/api/health")
def health():
    return {"status": "ok"}


@app.get("/api/stats")
def stats():
    conn = get_connection()
    total = conn.execute("SELECT COUNT(*) FROM bugs").fetchone()[0]
    groups = conn.execute(
        "SELECT COUNT(*) FROM (SELECT group_id FROM bugs GROUP BY group_id HAVING COUNT(*) > 1)"
    ).fetchone()[0]
    dupes = conn.execute("SELECT COUNT(*) FROM bugs WHERE status = 'Duplicate'").fetchone()[0]
    open_bugs = conn.execute("SELECT COUNT(*) FROM bugs WHERE status = 'Open'").fetchone()[0]
    conn.close()
    return {
        "total_bugs": total,
        "duplicate_groups": groups,
        "duplicates_caught": dupes,
        "open_bugs": open_bugs,
    }


@app.get("/api/bugs")
def list_bugs(search: str = "", module: str = ""):
    query = "SELECT * FROM bugs WHERE 1=1"
    params: list = []
    if search:
        query += " AND (title LIKE ? OR description LIKE ?)"
        params += [f"%{search}%", f"%{search}%"]
    if module:
        query += " AND module = ?"
        params.append(module)
    query += " ORDER BY id DESC"
    conn = get_connection()
    rows = conn.execute(query, params).fetchall()
    conn.close()
    return [row_to_dict(r) for r in rows]


@app.post("/api/bugs")
def create_bug(bug: BugCreate):
    """Save a bug report after checking it against every existing report."""
    conn = get_connection()
    existing = conn.execute("SELECT * FROM bugs ORDER BY id").fetchall()

    # Title is repeated so it carries more weight than the description.
    new_text = f"{bug.title} {bug.title} {bug.description}"
    existing_texts = [f"{r['title']} {r['title']} {r['description']}" for r in existing]
    scores = similarity_scores(new_text, existing_texts)

    best_match = None
    best_score = 0.0
    if scores:
        best_index = max(range(len(scores)), key=lambda i: scores[i])
        best_score = scores[best_index]
        best = existing[best_index]
        best_match = {
            "id": best["id"],
            "title": best["title"],
            "score": round(best_score * 100),
        }

    verdict = verdict_for(best_score)
    if verdict in ("duplicate", "possible") and best_match:
        # Join the group of the bug it duplicates.
        group_id = conn.execute(
            "SELECT group_id FROM bugs WHERE id = ?", (best_match["id"],)
        ).fetchone()[0]
        status = "Duplicate" if verdict == "duplicate" else "Open"
    else:
        group_id = (conn.execute("SELECT COALESCE(MAX(group_id), 0) FROM bugs").fetchone()[0]) + 1
        status = "Open"

    cursor = conn.execute(
        "INSERT INTO bugs (title, description, module, severity, status, reporter, group_id, created_at)"
        " VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
        (bug.title.strip(), bug.description.strip(), bug.module, bug.severity,
         status, bug.reporter.strip(), group_id,
         datetime.now().strftime("%Y-%m-%d %H:%M")),
    )
    new_id = cursor.lastrowid

    # Remember the similarity scores for every reasonably similar bug.
    for row, score in zip(existing, scores):
        if score >= 0.20:
            conn.execute(
                "INSERT INTO similarities (bug_id, similar_bug_id, score) VALUES (?, ?, ?)",
                (new_id, row["id"], score),
            )
    conn.commit()
    saved = row_to_dict(conn.execute("SELECT * FROM bugs WHERE id = ?", (new_id,)).fetchone())
    conn.close()

    return {"bug": saved, "verdict": verdict, "best_match": best_match}


@app.get("/api/groups")
def list_groups():
    """Only the groups that contain more than one report (the duplicates)."""
    conn = get_connection()
    rows = conn.execute(
        "SELECT * FROM bugs WHERE group_id IN"
        " (SELECT group_id FROM bugs GROUP BY group_id HAVING COUNT(*) > 1)"
        " ORDER BY group_id, id"
    ).fetchall()
    conn.close()
    groups: dict[int, list] = {}
    for row in rows:
        groups.setdefault(row["group_id"], []).append(row_to_dict(row))
    return [{"group_id": gid, "bugs": bugs} for gid, bugs in groups.items()]


@app.patch("/api/bugs/{bug_id}/status")
def update_status(bug_id: int, update: StatusUpdate):
    if update.status not in ("Open", "Fixed", "Duplicate"):
        raise HTTPException(status_code=400, detail="Invalid status")
    conn = get_connection()
    cursor = conn.execute("UPDATE bugs SET status = ? WHERE id = ?", (update.status, bug_id))
    conn.commit()
    conn.close()
    if cursor.rowcount == 0:
        raise HTTPException(status_code=404, detail="Bug not found")
    return {"id": bug_id, "status": update.status}


@app.post("/api/check")
def check_duplicate(check: CheckRequest):
    """Live duplicate check while the user is still typing (saves nothing)."""
    if len((check.title + check.description).strip()) < 8:
        return {"verdict": "new", "matches": []}
    conn = get_connection()
    existing = conn.execute("SELECT * FROM bugs ORDER BY id").fetchall()
    conn.close()
    new_text = f"{check.title} {check.title} {check.description}"
    texts = [f"{r['title']} {r['title']} {r['description']}" for r in existing]
    scores = similarity_scores(new_text, texts)
    ranked = sorted(zip(existing, scores), key=lambda pair: pair[1], reverse=True)
    matches = [
        {"id": row["id"], "title": row["title"], "module": row["module"],
         "group_id": row["group_id"], "score": round(score * 100)}
        for row, score in ranked[:3] if score >= 0.15
    ]
    best = ranked[0][1] if ranked else 0.0
    return {"verdict": verdict_for(best), "matches": matches}


@app.get("/api/bugs/{bug_id}")
def bug_detail(bug_id: int):
    """One bug, its group members, and its most similar reports."""
    conn = get_connection()
    bug = conn.execute("SELECT * FROM bugs WHERE id = ?", (bug_id,)).fetchone()
    if bug is None:
        conn.close()
        raise HTTPException(status_code=404, detail="Bug not found")
    members = conn.execute(
        "SELECT * FROM bugs WHERE group_id = ? AND id != ? ORDER BY id",
        (bug["group_id"], bug_id),
    ).fetchall()
    others = conn.execute("SELECT * FROM bugs WHERE id != ? ORDER BY id", (bug_id,)).fetchall()
    conn.close()
    text = f"{bug['title']} {bug['title']} {bug['description']}"
    texts = [f"{r['title']} {r['title']} {r['description']}" for r in others]
    scores = similarity_scores(text, texts)
    ranked = sorted(zip(others, scores), key=lambda pair: pair[1], reverse=True)
    similar = [
        {**row_to_dict(row), "score": round(score * 100)}
        for row, score in ranked[:4] if score >= 0.15
    ]
    return {
        "bug": row_to_dict(bug),
        "group_members": [row_to_dict(r) for r in members],
        "similar": similar,
    }


@app.delete("/api/bugs/{bug_id}")
def delete_bug(bug_id: int):
    conn = get_connection()
    cursor = conn.execute("DELETE FROM bugs WHERE id = ?", (bug_id,))
    conn.execute(
        "DELETE FROM similarities WHERE bug_id = ? OR similar_bug_id = ?",
        (bug_id, bug_id),
    )
    conn.commit()
    conn.close()
    if cursor.rowcount == 0:
        raise HTTPException(status_code=404, detail="Bug not found")
    return {"deleted": bug_id}


@app.get("/api/analytics")
def analytics():
    """Aggregates for the Analytics page charts."""
    conn = get_connection()

    def counts(column):
        rows = conn.execute(
            f"SELECT {column} AS label, COUNT(*) AS value FROM bugs"
            f" GROUP BY {column} ORDER BY value DESC"
        ).fetchall()
        return [row_to_dict(r) for r in rows]

    total = conn.execute("SELECT COUNT(*) FROM bugs").fetchone()[0]
    dupes = conn.execute("SELECT COUNT(*) FROM bugs WHERE status = 'Duplicate'").fetchone()[0]
    bugs = conn.execute("SELECT * FROM bugs ORDER BY id").fetchall()
    result = {
        "by_module": counts("module"),
        "by_severity": counts("severity"),
        "by_status": counts("status"),
        "total_bugs": total,
        "duplicates_caught": dupes,
        "duplicate_rate": round(dupes * 100 / total) if total else 0,
        "time_saved_hours": round(dupes * 0.5, 1),  # ~30 min review per duplicate
    }
    conn.close()

    # Most similar pairs across the whole database.
    pairs = []
    for i, bug in enumerate(bugs):
        rest = bugs[i + 1:]
        if not rest:
            continue
        text = f"{bug['title']} {bug['title']} {bug['description']}"
        texts = [f"{r['title']} {r['title']} {r['description']}" for r in rest]
        for row, score in zip(rest, similarity_scores(text, texts)):
            if score >= 0.30:
                pairs.append({
                    "bug_a": bug["id"], "title_a": bug["title"],
                    "bug_b": row["id"], "title_b": row["title"],
                    "score": round(score * 100),
                })
    result["top_pairs"] = sorted(pairs, key=lambda p: p["score"], reverse=True)[:6]
    return result


@app.post("/api/reset")
def reset():
    """Restore the sample data (handy before the demo)."""
    reset_db()
    return {"status": "reset"}
