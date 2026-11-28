# ClaimSense API image (Azure Container Apps, see deploy/main.bicep). The API only; the Streamlit portal is out of scope.
# Build from the code/ folder: docker build -t claimsense-api .
FROM python:3.12-slim
WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY app ./app
# The policy JSON sits at /app/policy.json (bicep policyPath default). The fictional fixture stands in for the data pack.
COPY tests/fixtures/policy.json /app/policy.json
# No API key here. The key arrives as an environment variable from Key Vault at runtime (AZURE_API_KEY).
EXPOSE 8000
CMD ["uvicorn", "app.main:create_app", "--factory", "--host", "0.0.0.0", "--port", "8000"]
