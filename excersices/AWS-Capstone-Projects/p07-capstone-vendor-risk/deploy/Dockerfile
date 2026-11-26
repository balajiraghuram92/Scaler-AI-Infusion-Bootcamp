# Build from code/, so the context holds only app/ and requirements.txt:
#   docker build -f deploy/Dockerfile -t vendor-risk-api code
# Secrets are not baked in. Set VENDOR_RISK_MODE and the variables from .env.example at run time
# (Azure Container Apps: secret references to Key Vault, see DESIGN.md section 5).
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /srv
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY app ./app
RUN useradd --create-home --uid 10001 appuser
USER appuser

EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=3s CMD python -c "import urllib.request,sys; sys.exit(0 if urllib.request.urlopen('http://127.0.0.1:8000/health').status==200 else 1)"
CMD ["uvicorn", "app.api:app", "--host", "0.0.0.0", "--port", "8000"]
