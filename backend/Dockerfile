FROM python:3.12-slim
WORKDIR /srv
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 TB_DOCKER_DESKTOP=1
COPY requirements.txt .
RUN python -m pip install --no-cache-dir -r requirements.txt \
    && useradd --create-home --uid 10001 bridge \
    && mkdir /srv/uploads && chown bridge:bridge /srv/uploads
COPY app/ app/
COPY web/ web/
USER bridge
EXPOSE 8000
HEALTHCHECK --interval=20s --timeout=6s --start-period=30s --retries=3 CMD ["python","-c","import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health',timeout=5).read()"]
CMD ["python","-m","uvicorn","app.main:app","--host","0.0.0.0","--port","8000"]
