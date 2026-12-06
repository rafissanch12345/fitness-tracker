FROM python:3.13.3-slim-bookworm@sha256:56a11364ffe0fee3bd60af6d6d5209eba8a99c2c16dc4c7c5861dc06261503cc
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 FITNESS_DATA_DIR=/data FITNESS_HOST=0.0.0.0 FITNESS_PORT=8080
WORKDIR /app
COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt && groupadd --gid 10001 fitness && useradd --uid 10001 --gid fitness --no-create-home fitness && mkdir /data && chown fitness:fitness /data
COPY src ./src
COPY serve.py ./
USER fitness
VOLUME ["/data"]
EXPOSE 8080
HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8080/health', timeout=3)" || exit 1
CMD ["python", "serve.py"]
