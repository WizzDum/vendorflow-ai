# VendorFlow AI — Deployment

## Architecture

- React frontend built with Vite.
- FastAPI serves the frontend and API from one service.
- PostgreSQL is used when `DATABASE_URL` is configured.
- SQLite is the local-development fallback.
- Uploaded document bytes are stored in the database.
- Local upload files are retained for extraction and backward-compatible downloads.
- Tesseract OCR and English language data are installed in the container.

## Build

Run from the repository root:

    docker build -t vendorflow .

## Run locally

    docker volume create vendorflow-data
    docker run --name vendorflow \
      -p 8000:8000 \
      -v vendorflow-data:/data \
      vendorflow

Open http://localhost:8000

## Database configuration

For a persistent hosted deployment, configure `DATABASE_URL` with a PostgreSQL connection string in the hosting provider's environment variables.

The application converts standard `postgres://` and `postgresql://` URLs to the psycopg driver format.

Keep the connection string secret. Never commit it to Git or paste it into public issues or chats.

When `DATABASE_URL` is not configured, the application uses SQLite under `/data`. That is suitable for local development or a deployment with a genuinely persistent volume, but not for an ephemeral hosting filesystem.

Application tables are created automatically on startup. Uploaded document bytes are stored in PostgreSQL alongside their document records.

## Security and operating constraints

- Use HTTPS at the hosting provider.
- Store database credentials as environment variables, never in Git.
- `/api/health` is intentionally public.
- Reviewer identity is not individually authenticated.
- Run one application instance with one Uvicorn worker unless database and concurrency behaviour are deliberately re-evaluated.
- The risk score is a preliminary review-prioritisation aid, not a fraud verdict.
- OCR and identifier matching do not establish document authenticity.
- No government registry or bank verification is performed.
