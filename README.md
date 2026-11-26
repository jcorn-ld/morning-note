### A. Setup

Python 3.11, one variable locally.

	git clone <repo> && cd <repo>
	python -m venv .venv && source .venv/bin/activate
	pip install -r requirements.txt
	cp .env.example .env   # set ANTHROPIC_API_KEY and MORNING_NOTE_STUBS=0
	python manage.py runserver

No database in use (a throwaway sqlite config exists so a stray migrate is
harmless). The page opens on one ticker and computes that one, a minute or
two cold; `python manage.py refresh_brief` does all twenty in about two
minutes. Tests are `python -m pytest`, in stub mode.

Deploy: one Railway web service, start command in `railway.json`, Python
3.11 pinned, no plugins. Variables: `ANTHROPIC_API_KEY`, `DJANGO_SECRET_KEY`,
`MORNING_NOTE_SCHEDULER=1` (7am run).

### B. Coding tools

Claude Code in the Claude desktop app (Fable 5.1), in gated steps with me
setting scope and reviewing each one. I wrote the yfinance client and the
NYSETime class; the other clients were patterned on them. The Railway
deploy was mine through the dashboard.

### C. What I would do with four more hours

* Pull the theses into a structured format. All 20 docx files have the same
  sections (price target, key drivers, "thesis broken"); a one-time
  extraction into json per position (`target`, `drivers`,
  `kill_conditions`, `horizon`) lets the morning prompt ask whether
  anything tripped a condition, and how far price is from target.

* Positioning and returns in the UI. positions.csv has side, shares, entry
  price, and pct_of_nav; join to the latest close for unrealized return and
  NAV-weighted exposure, with a "since entry" chart range showing entry and
  target. A tripped condition on a 9% position belongs higher on the page
  than one on a 1% position.

* Diff against yesterday. Keep the prior day's read and compare, so the top
  of the page is what changed; otherwise the PM learns to skim it.

* Static export. Render the HTMX panel inline and add a `render_note`
  command that writes the page to a file from the same functions the view
  uses, so a cron can commit it somewhere static as a fallback.

* Company-name fallback on news. Yahoo search returns nothing for MTG and
  pollutes others; search by name when the ticker comes back thin.

### D. What I would do with four more days

* Real data model. State today is the csv, the docx files, and a disk
  cache. SQL with a schema for positions, versioned theses, daily
  runs, and the model's per-day call per position, kept to one container
  so it stands up inside a client's own environment.

* Per-user logins and storage. Different people at a firm hold different
  books and different theses on the same tickers, so everything gets a user
  (eventually a firm) attached, and the 7am run renders each user's page.

* Thesis builder/migration tool. Import a docx, have the model propose the
  extraction, let the user correct it before it saves, plus a form for
  targets and conditions. The 20 existing theses are the first migration.

* Alerts and a feedback loop. Alerts come off the thesis record (price
  through target, condition tripped, drawdown past a threshold) to
  email/slack at 7am. Every call is stored with its trace and the user
  marks whether it was right, which builds a labeled set of past days to
  run prompt changes and new models against before they ship. 

### Design notes

The brief asked for an html file; I built a django app because the page,
the per-position panel, and the morning warm-up share the same functions,
and a server was the fastest way to get something openable on a phone.
State is positions.csv, the docx files, and a diskcache. Every network call
is memoized in the client that makes it, so the warm-up and a page view
can't diverge.

The scheduler runs weekdays every 5 minutes from 06:30 to 07:30 ET. Prices
and headlines cache for 9 minutes; the AI read per position caches for the
day, rolling at 06:00. A 7:00 open costs nothing, an afternoon open
refetches prices for a few seconds, and nothing triggers a second model
call that day. The header shows the last run time.

One model call per position per day, about 20k tokens at the ~50 articles
Yahoo returns, so ~400k tokens a morning. The reply is a strict json
schema; articles go in keyed by short labels and map back by dictionary,
so a summary can't land on the wrong article. Score above 0.5 supports the
thesis; the percent shown is the strength of the stated verdict, so 0.47
reads "doesn't support, 53%".

yfinance because it's free and keyless. It's an unofficial Yahoo wrapper
and breaks when Yahoo changes, so it sits behind an adapter and is the
first thing I'd swap. `refresh_brief` warms caches and doesn't write a
file; curling the index misses the HTMX panel.

Rough edges: Yahoo search is loose (unrelated companies, caps near 50, MTG
returns nothing); paywalled articles come back as consent-page text; the
first open after a deploy is cold until the next morning window (gunicorn
timeout raised for that); a symbol that hangs leaks a thread until
restart, and moving the run to a subprocess is the fix.