# Production image: gunicorn serves the API, WhiteNoise the admin files.
FROM python:3.14-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 DATABASE_PATH=/data/db.sqlite3
WORKDIR /app
# /data holds the SQLite database (a volume on the server)
RUN useradd --create-home app && mkdir -p /data && chown app /data
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
# Collected as root, readable for everyone; the key is only needed for this step
RUN SECRET_KEY=build-only python manage.py collectstatic --noinput -v 0
USER app
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=5s --retries=3 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/admin/login/', timeout=4)" || exit 1
CMD ["sh", "-c", "python manage.py migrate --noinput && python manage.py create_guest_user && exec gunicorn core.wsgi:application --bind 0.0.0.0:8000 --workers 2 --access-logfile -"]
