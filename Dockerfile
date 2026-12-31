# SPDX-License-Identifier: AGPL-3.0-or-later
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PLINKATHON_HOST=0.0.0.0 \
    PLINKATHON_PORT=8777 \
    PLINKATHON_DATA=/data \
    PLINKATHON_OPEN_BROWSER=0

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY plinkathon ./plinkathon

RUN useradd --system --uid 10001 --no-create-home plinkathon \
 && mkdir -p /data && chown plinkathon /data
USER plinkathon

VOLUME /data
EXPOSE 8777
HEALTHCHECK --interval=30s --timeout=3s --start-period=5s \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8777/api/health')" || exit 1

CMD ["python", "-m", "plinkathon"]
