"""
Loaded by gunicorn automatically from the working directory, whatever start command launches it.
A cold ticker (no cache yet) fetches up to 100 article bodies and makes one model call, which can take
a couple of minutes; the default 30 s worker timeout killed those requests on Railway.
"""

timeout = 300          # seconds a worker may spend on one request
threads = 4            # one long panel request must not block the positions table and chart
graceful_timeout = 30
