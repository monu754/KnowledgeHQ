FROM python:3.12-slim
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 PIP_NO_CACHE_DIR=1
WORKDIR /app
RUN groupadd -r knowledge && useradd -r -g knowledge -m knowledge && mkdir /data && chown knowledge:knowledge /data
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY --chown=knowledge:knowledge . .
USER knowledge
EXPOSE 8000
CMD ["uvicorn","app.main:app","--host","0.0.0.0","--port","8000","--no-access-log"]
