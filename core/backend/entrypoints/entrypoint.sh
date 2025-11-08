#!/bin/bash

set -e

export DJANGO_SETTINGS_MODULE=resec.settings
echo "Using settings: $DJANGO_SETTINGS_MODULE"

python3 manage.py migrate --noinput
python3 manage.py collectstatic --noinput || true
python3 manage.py runserver 0.0.0.0:8000


exec "$@"
