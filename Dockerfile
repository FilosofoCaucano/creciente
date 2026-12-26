FROM python:3.13-slim
WORKDIR /app
COPY pyproject.toml ./
COPY creciente creciente
COPY api api
RUN pip install --no-cache-dir . && useradd --no-create-home creciente
USER creciente
EXPOSE 8000
CMD ["uvicorn", "api.main:app", "--host", "0.0.0.0", "--port", "8000"]
