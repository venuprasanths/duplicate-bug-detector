# 🐞 BugGroup — Duplicate Bug Report Detection System

Software teams receive many bug reports describing the same issue, and
developers waste time reviewing duplicates. **BugGroup** checks every new
report against all existing reports using **TF-IDF + Cosine Similarity**,
flags duplicates with a similarity percentage, and groups reports of the
same issue together automatically.

## Tech stack

| Layer | Technology |
|---|---|
| Frontend | HTML, CSS, JavaScript |
| Backend | Python, FastAPI |
| Duplicate detection | scikit-learn (TF-IDF + Cosine Similarity) |
| Database | SQLite |
| Deployment | Docker (single container, port 8000) |

## Pages in the app

| Page | What it shows |
|---|---|
| **Dashboard** | Totals, recent reports, bugs by module, verdict thresholds |
| **Report Bug** | Bug form with a **live duplicate check** that updates as you type |
| **Bug Reports** | All reports with search + module / status / severity filters; click a bug for its detail and similar reports |
| **Duplicate Groups** | Reports of the same issue grouped together |
| **Analytics** | Duplicate rate, developer hours saved, charts by module / severity / status, most similar pairs |
| **How It Works** | The TF-IDF algorithm and system architecture, for the presentation |

## How duplicate detection works

1. **Preprocess** — lowercase, remove punctuation and stopwords, normalise
   synonyms (`unable`/`cannot` → `not`, `responding` → `working`,
   `sign in` → `login`, `crashes`/`freezes` → `crash`).
2. **TF-IDF** — each report becomes a vector; rare, meaningful words like
   *login* or *checkout* get higher weight.
3. **Cosine similarity** — compares the new report with every existing one.
4. **Verdict** — ≥ 55% = **Duplicate** (joined to that bug's group),
   32–55% = **Possible duplicate** (grouped for review), below that = **New bug**.

## Project structure (2 members, 2 parts)

```
duplicate-bug-detector/
├── frontend/            ← Member 1: UI + Docker + docs
│   ├── index.html
│   ├── styles.css
│   └── app.js
├── backend/             ← Member 2: API + ML + database
│   ├── main.py          (FastAPI routes)
│   ├── similarity.py    (TF-IDF duplicate detection)
│   ├── database.py      (SQLite tables + sample data)
│   └── requirements.txt
├── Dockerfile           ← Member 1: Docker + docs
├── README.md
├── .dockerignore
└── .gitignore
```

## Run with Docker (demo)

```bash
docker build -t bug-detector .
docker images
docker run -d -p 8000:8000 --name bug-detector-app bug-detector
docker ps
docker logs bug-detector-app
```

Open **http://localhost:8000** in the browser.

Port mapping is `host:container`. If the evaluator asks for a different
host port, only the left side changes — the app still listens on 8000
inside the container:

```bash
docker run -d -p 8080:8000 --name bug-detector-app bug-detector
# now open http://localhost:8080
```

Stop and remove the container:

```bash
docker stop bug-detector-app
docker rm bug-detector-app
```

## Run locally (without Docker)

```bash
pip install -r backend/requirements.txt
uvicorn backend.main:app --reload --port 8000
```

Open http://localhost:8000

## Demo script

1. Open the app — the **Dashboard** shows sample bugs and 2 duplicate groups.
2. Go to **Report Bug** and type the title **"Cannot login, button does not respond"**
   and description **"Login button not working after entering password"** —
   watch the **live duplicate check** flag the match before you submit. Then submit it.
3. The system flags it as a duplicate of the existing login bug with a
   similarity percentage and adds it to the same group.
4. Open the **Duplicate Groups** page to show all reports of the same
   issue grouped together.
5. Show the **Analytics** page (duplicate rate, hours saved) and **How It Works**
   (algorithm + architecture) while explaining.
6. Use **↺ Reset demo data** in the sidebar to restore the sample bugs before presenting again.

## API

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/api/stats` | Dashboard counts |
| GET | `/api/bugs?search=&module=` | List / search bugs |
| POST | `/api/bugs` | Submit a bug + duplicate check |
| POST | `/api/check` | Live duplicate check while typing (saves nothing) |
| GET | `/api/bugs/{id}` | Bug detail + group members + similar reports |
| DELETE | `/api/bugs/{id}` | Delete a bug |
| GET | `/api/analytics` | Charts data, duplicate rate, most similar pairs |
| GET | `/api/groups` | Duplicate groups |
| PATCH | `/api/bugs/{id}/status` | Update status (Open / Fixed / Duplicate) |
| POST | `/api/reset` | Restore sample data |
| GET | `/api/health` | Health check |
