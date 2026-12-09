FROM python:3.12-slim

WORKDIR /app

COPY pyproject.toml ./
COPY powerplant/ ./powerplant/
RUN pip install --no-cache-dir .

RUN useradd --create-home app
USER app

EXPOSE 8888

# Exec form: SIGTERM reaches uvicorn directly, so the container stops cleanly.
CMD ["python", "-m", "powerplant"]