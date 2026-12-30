# BugGroup — Duplicate Bug Report Detection System
# Build:  docker build -t bug-detector .
# Run:    docker run -d -p 8000:8000 --name bug-detector-app bug-detector
# Open:   http://localhost:8000

# 1. Base image
FROM python:3.12-slim

# 2. Working directory inside the container
WORKDIR /app

# 3. Install dependencies first (cached unless requirements change)
COPY backend/requirements.txt ./backend/requirements.txt
RUN pip install --no-cache-dir -r backend/requirements.txt

# 4. Copy the application code (backend + frontend)
COPY backend ./backend
COPY frontend ./frontend

# 5. The container listens on port 8000
EXPOSE 8000

# 6. Start command
CMD ["uvicorn", "backend.main:app", "--host", "0.0.0.0", "--port", "8000"]
