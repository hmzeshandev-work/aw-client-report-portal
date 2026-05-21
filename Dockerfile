FROM python:3.11-slim

# WeasyPrint system deps: pango + cairo are pulled in via libpango
RUN apt-get update && apt-get install -y --no-install-recommends \
        libpango-1.0-0 \
        libpangoft2-1.0-0 \
        libcairo2 \
        libgdk-pixbuf-2.0-0 \
        shared-mime-info \
        fonts-dejavu-core \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

ENV PORTAL_DB=/data/portal.db
EXPOSE 8000

# Seed on first boot (idempotent), then start the server.
# Bind to $PORT when the host provides one (Railway, Render); fall back to 8000 locally.
CMD ["sh", "-c", "python seed.py && uvicorn main:app --host 0.0.0.0 --port ${PORT:-8000}"]
