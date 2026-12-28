# VendorFlow AI — Deployment

## Architecture

- React frontend built with Vite.
- FastAPI serves the frontend and API from one service.
- SQLite stores application and review history.
- Database and uploaded documents live under /data.
- Tesseract OCR and English language data are installed in the container.

## Build

Run from the repository root:

    docker build -t vendorflow .

## Run locally

    docker volume create vendorflow-data

    docker run --name vendorflow \
      -p 8000:8000 \
      -v vendorflow-data:/data \
      -e VENDORFLOW_AUTH_USER=reviewer \
      -e VENDORFLOW_AUTH_PASSWORD='replace-with-a-long-random-password' \
      vendorflow

Open http://localhost:8000

## Persistent storage

Mount a persistent disk or volume at /data.

This directory contains:
- vendorflow.db
- uploads/

Do not use ephemeral container storage for application data.
Back up the database and uploads together.

## Security and operating constraints

- Configure both authentication environment variables.
- Use HTTPS at the hosting provider.
- Store credentials as environment variables, never in Git.
- /api/health is intentionally public.
- Run one application instance with one Uvicorn worker.
- Do not scale this SQLite deployment horizontally.
- The risk score is a preliminary review-prioritisation aid, not a fraud verdict.
- OCR and identifier matching do not establish document authenticity.
