FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt && useradd -m appuser && mkdir -p /app/data && chown appuser:appuser /app/data
COPY app ./app
USER appuser
ENV ENERGY_DB=/app/data/energy.db
EXPOSE 8000
CMD ["uvicorn","app.main:app","--host","0.0.0.0","--port","8000"]
