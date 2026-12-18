# GitHub Developer Aggregator

Run locally with Python 3.13+ and uv.

    uv sync --locked
    uv run fastapi dev app/main.py

Open http://127.0.0.1:8000/docs or try the comparison endpoint.

    curl 'http://127.0.0.1:8000/github/compare?users=alice&users=bob'

The endpoint accepts up to 10 usernames and preserves input order.
Omitting users compares torvalds and gvanrossum. A failed GitHub lookup
returns 502 for the whole request.

Optional settings are listed in .env.example. MAX_RETRIES counts the first attempt.
Run offline tests with `uv run pytest -q`.
