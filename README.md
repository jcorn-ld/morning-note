# Morning Brief

Daily portfolio dashboard: price action and news for each position, read against its thesis.

## A. Setup

```
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env            # paste your OPENAI_API_KEY
python manage.py migrate
python manage.py refresh_brief  # builds today's rows
python manage.py runserver
```

Inputs live in `assets/` (`positions.csv`, `theses/*.docx`).

## Layout

```
manage.py
web/          Django: urls (routing), views (controllers), models, templates, static, management commands
multiplier/   Pure Python library. Never imports django.
assets/       positions.csv and thesis DOCX files
tests/
```

Rule of thumb: a view parses the request, calls `multiplier.*`, renders. `refresh_brief` does the same from the command line.

## Deploy (Railway)

1. New project → Deploy from GitHub repo → this repo. The `Procfile` is the start command.
2. Add the Postgres plugin (injects `DATABASE_URL`).
3. Set variables: `OPENAI_API_KEY`, `DJANGO_SECRET_KEY`. `RAILWAY_PUBLIC_DOMAIN` is injected and already wired into `ALLOWED_HOSTS`.
4. Add a second service from the same repo as a cron job, start command `python manage.py refresh_brief`, with the same `DATABASE_URL` and `OPENAI_API_KEY` variables.

## B. Coding tools used

_TODO_

## C. Four more hours

_TODO_

## D. Four more days

_TODO_
