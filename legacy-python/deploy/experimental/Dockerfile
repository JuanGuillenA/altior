FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /srv/altior
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY altior ./altior
RUN useradd --system --uid 10001 altior && mkdir -p /var/lib/altior && chown -R altior:altior /srv/altior /var/lib/altior
USER 10001
ENV ALTIOR_SYNC_DB=/var/lib/altior/sync.db
EXPOSE 8000
CMD ["uvicorn","altior.sync_server:app","--host","0.0.0.0","--port","8000","--proxy-headers"]
