# Amazing Bargain Central

Supports Python 3.12, 3.13, 3.14, 64-bit Windows.
(Offline install and all tests verified on 3.14.2; 3.12/3.13 wheel sets verified with pip's resolver;
3.10/3.11 are not supported offline because `wheels/` has no cp310/cp311 builds of Pillow, cffi, MarkupSafe, wrapt.
See `evidence/offline_install_check.txt`.)

Flask + SQLite (`sqlite3`, parameterised queries, no ORM). Runs offline on Windows.

## How to te

### Install and run on Windows

`wheels/` holds every package for Python 3.12-3.14 on win_amd64, pinned in `requirements.txt`.

```
python -m venv .venv
.venv\Scripts\activate
pip install --no-index --find-links wheels -r requirements.txt
python app.py init-db        # creates instance\shop.db and prints the admin password ONCE
python app.py                # http://127.0.0.1:5000
```

Optional demo data (6 products; sellers Seller1-2; customers Customer1, who bought and reviewed the Desk Lamp, and Customer2):

| Username | Role | Created by | What it can do / demonstrates |
|---|---|---|---|
| `shopadmin` | admin | `python app.py init-db` | Manage users (suspend, unlock), activate/deactivate any product, edit any product, view analytics and the audit log |
| `Seller1` | seller | `python seed_demo.py` | Owns Wireless Mouse, USB-C Cable, Mechanical Keyboard, Laptop Stand; gets 403 when editing Seller2's products |
| `Seller2` | seller | `python seed_demo.py` | Owns Noise-Cancelling Headphones and Desk Lamp |
| `Customer1` | user (customer) | `python seed_demo.py` | Has bought the Desk Lamp and left a formatted review on it |
| `Customer2` | user (customer) | `python seed_demo.py` | No purchases, so the review form is refused (purchase-before-review) |

Passwords are random and printed once when each account is created; only their Argon2id hashes are stored.
Customers can also become sellers with the "Become a seller" button.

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
