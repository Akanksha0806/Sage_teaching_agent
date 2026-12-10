# ── Stage 1: build the React frontend ────────────────────────────────────────
FROM node:20-slim AS frontend-builder

WORKDIR /app/frontend
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci --ignore-scripts
COPY frontend/ ./
RUN npm run build


# ── Stage 2: production Python image ─────────────────────────────────────────
FROM python:3.11-slim

# Keep Python output unbuffered (important for container logs)
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1

WORKDIR /app

# Install Python dependencies first (layer is cached unless requirements change)
COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

# Copy the entire project
COPY . .

# Bring in the built frontend from Stage 1
COPY --from=frontend-builder /app/frontend/dist ./frontend/dist

# Create the data directory (sage_state.json is auto-seeded at first run)
RUN mkdir -p data

# Expose the port uvicorn will listen on
EXPOSE 8000

# Start the server.
# PORT env var is read by api/server.py; hosting platforms set it automatically.
CMD ["uvicorn", "api.server:app", "--host", "0.0.0.0", "--port", "8000"]
