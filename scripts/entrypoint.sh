#!/bin/sh
set -eu

python -m nema_ai.cli bootstrap
exec gunicorn --config gunicorn.conf.py nema_ai.wsgi:app

