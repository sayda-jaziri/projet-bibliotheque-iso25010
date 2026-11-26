FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY app ./app
COPY scripts ./scripts

# Ne pas exécuter en root
RUN useradd --create-home appuser
USER appuser

EXPOSE 8000
# --no-server-header : ne pas annoncer la version du serveur (TP3, test D02)
CMD ["sh", "-c", "python -m scripts.seed --livres ${SEED_LIVRES:-200} && uvicorn app.main:app --host 0.0.0.0 --port 8000 --no-server-header --workers ${WORKERS:-2}"]
