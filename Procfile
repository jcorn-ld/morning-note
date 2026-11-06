web: python manage.py collectstatic --noinput && gunicorn web.wsgi --bind 0.0.0.0:$PORT --timeout 300 --threads 4
