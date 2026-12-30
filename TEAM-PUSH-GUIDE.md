# Team Push Guide — 2 members, 2 parts, 1 GitHub repo

One common repository for the team. Each member pushes only their own
part, in their own commit, from their own GitHub account.

| Member | Part | Files | Commit message |
|---|---|---|---|
| Member 1 | Frontend + Docker + docs | `frontend/`, `Dockerfile`, `README.md`, `TEAM-PUSH-GUIDE.md`, `.dockerignore`, `.gitignore` | `Add frontend UI, Dockerfile and project documentation` |
| Member 2 | Backend + ML + DB | `backend/` | `Add FastAPI backend with TF-IDF duplicate detection and SQLite database` |

## Step 1 — Create the repo (any one member)

1. On GitHub, create a new repository, e.g. `duplicate-bug-detector`
   (do **not** tick "Add a README" — Member 1 pushes the README).
2. Go to **Settings → Collaborators** and add the other member.
3. The other member accepts the invitation from their email / GitHub notifications.

## Step 2 — Each member pushes their part

Everyone runs the same steps, only the `git add` line and commit
message change. **Push one by one, not all at the same time**, and
always `git pull` before pushing so you get the previous member's files.

```bash
git clone https://github.com/<owner>/duplicate-bug-detector.git
cd duplicate-bug-detector
git pull
```

Now unzip **your** zip file inside this folder (it already has the
correct folder structure), then:

**Member 1 (frontend + Docker + docs):**
```bash
git add frontend Dockerfile README.md TEAM-PUSH-GUIDE.md .dockerignore .gitignore
git commit -m "Add frontend UI, Dockerfile and project documentation"
git push
```

**Member 2 (backend):**
```bash
git add backend
git commit -m "Add FastAPI backend with TF-IDF duplicate detection and SQLite database"
git push
```


If `git push` is rejected because a teammate pushed first:

```bash
git pull --rebase
git push
```

## Step 3 — Verify together

After both pushes, everyone clones/pulls the final repo and checks
the full project runs:

```bash
git pull
docker build -t bug-detector .
docker run -d -p 8000:8000 --name bug-detector-app bug-detector
```

Open http://localhost:8000 — the complete app should load.
Every member should be able to explain their own part and run these
commands in the evaluation.
