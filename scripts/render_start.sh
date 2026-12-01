#!/usr/bin/env bash
# Startscript voor Render (gratis plan).
#
# Het gratis plan heeft geen permanente schijf. Openbare uploads staan daarom
# in een tijdelijke media-map en worden bij iedere (her)start opnieuw uit de
# demo-assets opgebouwd. De database staat in Render Postgres en blijft wel
# bewaard.
set -euo pipefail

python manage.py migrate --noinput
python manage.py ensure_demo
python manage.py set_admin "${DJANGO_ADMIN_USERNAME:-Tulip}" "${DJANGO_ADMIN_PASSWORD_AR:-Tulip1234}"

exec gunicorn config.wsgi:application \
  --bind "0.0.0.0:${PORT:-8000}" \
  --workers "${WEB_CONCURRENCY:-2}" \
  --timeout 120 \
  --access-logfile -
