# Amazing Bargain Central - secure e-commerce prototype

Supports Python 3.12, 3.13, 3.14, 64-bit Windows.
(Offline install and all tests verified on 3.14.2; 3.12/3.13 wheel sets verified with pip's resolver;
3.10/3.11 are not supported offline because `wheels/` has no cp310/cp311 builds of Pillow, cffi, MarkupSafe, wrapt.
See `evidence/offline_install_check.txt`.)

Flask + SQLite (`sqlite3`, parameterised queries, no ORM). Runs offline on Windows.

Standard controls use well-known libraries, because hand-written crypto, token or image-parsing code is where
subtle bugs hide:

- **argon2-cffi** (Argon2id password hashing): Argon2id is OWASP's first choice for password storage. It is salted and
  memory-hard, so GPU guessing is expensive, and the library handles salts, encoding and rehash checks correctly.
- **Flask-WTF** (CSRF tokens + forms): `CSRFProtect` checks a signed, time-limited token on every POST, so no route
  can forget the check; it replaced a hand-written session token that never expired (BUGFIXES.md Fix 1).
- **Flask-Limiter** (rate limits): per-IP and per-account limits with one decorator per route and a standard 429
  response, instead of hand-written counters that are easy to get wrong.
- **Pillow** (image checks): actually decodes the file (`verify()`, pixel limit against decompression bombs) and
  re-encodes it to PNG, which removes hidden payloads and metadata. Checking the extension or magic bytes alone
  cannot do that.

The controls that demonstrate understanding are written by hand: the review renderer (`review_render.py`), the
authorisation decorators, the ownership and purchase-before-review checks, the login throttling (progressive delay
per username + IP) and the redirect check (`app.py`, `security.py`).

## Install and run on Windows (no internet needed)

`wheels/` holds every package for Python 3.12-3.14 on win_amd64, pinned in `requirements.txt`.

```
python -m venv .venv
.venv\Scripts\activate
pip install --no-index --find-links wheels -r requirements.txt
python app.py init-db        # creates instance\shop.db and prints the admin password ONCE
python app.py                # http://127.0.0.1:5000
```

Optional demo data (6 products; sellers Seller1-2; customers Customer1, who bought and reviewed the Desk Lamp, and Customer2):

```
python seed_demo.py          # safe to re-run; new demo passwords are printed ONCE (only hashes are stored)
```

## Tests and evidence

```
python -m unittest -v                     # 207 tests, temporary databases only
python evidence\collect_evidence.py      # writes evidence\evidence_report.txt (fresh temp DB, test accounts)
```

## Layout
- `app.py` - routes, authorisation decorators, ownership/purchase checks, login throttling, checkout, logging, headers, error pages
- `security.py` - Argon2id hashing, allow-list validation, safe-redirect check, log cleaning
- `forms.py` - Flask-WTF forms (my validation rules as WTForms validators)
- `review_render.py` - hand-written escape-first review formatter
- `image_upload.py` - magic bytes, Pillow verify, pixel limit, PNG re-encode, random names
- `schema.sql` - database tables
- `templates/`, `static/style.css` - plain HTML/CSS, no JavaScript, no external resources
- `tests/` - unit tests for every control
- `evidence/` - saved test runs, reproductions and the evidence report
- `BUGFIXES.md` - every fix: bug, file:line, before/after, source, test, commit
- `LIMITATIONS.md` - what is not implemented and why
- `REPORT_FACTS.md` - figures for the report: environment, where each control lives, fixes, Bandit and ZAP results
- `instance/` - database, secret key, security log, uploads (git-ignored, created on first run)
