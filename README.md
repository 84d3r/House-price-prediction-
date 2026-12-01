# Report facts

Every figure here was produced by running the code; the evidence file is named next to it.
Recorded on 2026-11-30, Windows 11 (AMD64), Python 3.14.2.

## 1. Environment

| Item | Value | Evidence |
|---|---|---|
| Python | 3.14.2 used for development; complete wheel sets for 3.12, 3.13, 3.14 (win_amd64) | `evidence/offline_install_check.txt` |
| Flask / Werkzeug / Jinja2 | 3.1.3 / 3.1.9 / 3.1.6 | `requirements.txt` |
| Flask-WTF / WTForms | 1.3.0 / 3.3.2 | `requirements.txt` |
| Flask-Limiter / limits | 4.1.1 / 5.8.0 (storage `memory://`) | `requirements.txt` |
| argon2-cffi | 25.1.0 (bindings 26.2.0) | `requirements.txt` |
| Pillow | 13.0.0 | `requirements.txt` |
| Offline install | fresh venv, `pip install --no-index --find-links wheels -r requirements.txt`: 3.14.2 OK and 161/161 tests (run before the banner test existed); 3.11.9 fails (no cp311 Pillow wheel) | `evidence/offline_install_check.txt` |
| Unit tests | 207, all passing (standard-library `unittest`) | `evidence/test_run_39_report_facts_refresh.txt` |
| Bandit 1.9.4 | run 1: 1 Medium (B704, false positive); run 2: no issues, 1 nosec; run 3 (after the ZAP helper scripts were added): no issues, 2 nosec (B704, B105 false positive) | `evidence/bandit_run1.txt`, `bandit_run2.txt`, `bandit_run3.txt` |
| ZAP 2.17.1 baseline | before: Low 1 (10036), Info 2; after fix: Low 0, Info 3 | `evidence/zap_baseline_before.md`, `zap_baseline_after.md` |
| ZAP 2.17.1 authenticated active scan | run 1: High 1 (40018), Info 4; re-run after Fixes 7-9: High 1 (40018), Info 5. All 40018 instances verified false positive; 0 HTTP 500 in both | `evidence/zap_active_auth.md`, `zap_active_auth_after.md`, `zap_sqli_verification.txt` |
| Control checks | 24 of 24 passed against a fresh temporary DB | `evidence/evidence_report.txt` |

Tests per file: security 33, uploads 25, reviews 18, login throttling 17, seller products 15, checkout 13, products 12,
analytics 10, admin products 9, error pages 9, session 9, demo seed 8, ZAP triage 8, redirects 7, rate limits 6,
POST-only 4, templates 3, server banner 1.

## 2. Where each control lives

Line numbers are `file:function:line` at commit `9dd4cd3` (the `def` line; a single number after a function is a line inside it).

| Control | Written by | Code | Tests |
|---|---|---|---|
| Password hashing: Argon2id t=2, m=19456 KiB, p=1, rehash on login, legacy scrypt upgrade | library (argon2-cffi) | `security.py:HASHER:12`, `hashPassword:15`, `verifyPassword:32`, `needsRehash:42`; `app.py:login:494` (rehash at :519) | `test_security.py` PasswordHashing, AuthFlow |
| CSRF on every POST | library (Flask-WTF `CSRFProtect`) | `app.py:58` `csrf = CSRFProtect(app)`, `app.py:csrfRejected:200` | `testPostWithoutCsrfIsRejected`, `test_post_only.py` |
| Form validation (username, email, password 15-128, product, review, quantity, upload) | WTForms validators wrapping my rules | `forms.py:RegisterForm:35`, `ProductForm:67`, `BuyForm:78`, `ReviewForm:82`, `ImageForm:87`; `security.py:validateUsername:69`, `validateEmail:81`, `validatePassword:87` | `test_security.py` Validation, `test_seller_products.py` |
| Review renderer: escape everything, then only `<strong> <em> <ul> <li> <p>` | **by hand** | `review_render.py:renderReview:38` (escape at :39; the only `Markup` in the app at :48) | `test_reviews.py` ReviewRenderer |
| `loginRequired` / `roleRequired` decorators | **by hand** | `app.py:loginRequired:249`, `roleRequired:258` | `test_security.py` Authorisation, `test_admin_products.py` |
| Seller ownership check | **by hand** | `app.py:canManage:303`, `requireOwnerOrAdmin:545` (called in `productEdit:582`, `productImage:615`) | `testOtherSellerGets403AndNothingChanges` |
| Purchase-before-review | **by hand** | `app.py:hasPurchased:323`, `review:336` (check at :340) | `testNoPurchaseIsBlockedAndLogged` |
| Login throttling: failures per (username, client IP); 3 free, then 2^n s delay (cap 15 min, HTTP 429); 50 failures/hour on one account -> every IP waits; admin "Unlock account"; same response for unknown users | **by hand** | `app.py:failureDelay:464`, `loginWaitSeconds:471`, `recordLoginFailure:482`, `login:494`, `adminUnlock:747`; table `login_failures` in `schema.sql` | `tests/test_login_throttle.py`, `testThrottledRealUserLooksLikeUnknownUser` |
| Open-redirect check on `next` | **by hand** | `security.py:isSafeNext:107`; used in `app.py:login:494` and `loginPage:244` | `test_redirects.py` |
| Checkout: DB price only, `BEGIN IMMEDIATE`, `WHERE stock >= ?` + rowcount | by hand (sqlite3) | `app.py:placeOrder:366` (`BEGIN IMMEDIATE` :368, `WHERE stock >= ?` :376), `buy:392` | `test_checkout.py` incl. 5-thread race |
| Image upload: magic bytes, `MAX_IMAGE_PIXELS`, `verify()`, re-encode to PNG, random name, regex-checked serving | Pillow + my checks | `image_upload.py:sniffFormat:20` (magic bytes), `processImage:37` (`verify()` :48), `MAX_IMAGE_PIXELS` :11, `saveImage:67`, `isValidName:73`; `app.py:productImage:615`, `imageFile:646` | `test_uploads.py` |
| Rate limits: login 10/min/IP, register 5/h/IP, reviews 5/h and uploads 10/h per account | library (Flask-Limiter) | `app.py:67` `limiter`, `userOrIpKey:62`; decorators at :334 (review), :441 (register), :493 (login), :613 (upload) | `test_rate_limits.py` |
| Session: HttpOnly, SameSite=Lax, 30-minute lifetime, cleared at login (fixation), user reloaded on every request; client IP from the socket, not `X-Forwarded-For` | Flask session + my settings | `app.py:49-57` config (lifetime :54), `loadUser:165`, `login:494` (`session.clear()` :525) | `tests/test_session.py`, `testCookieFlags` |
| Security log (one cleaned line per event) | by hand (`logging`) | `app.py:logEvent:89`, `security.py:cleanForLog:101` | `test_security.py` SecurityLogging |
| Admin audit trail | by hand | `app.py:audit:157` | audit assertions in admin tests |
| Analytics: user id, event, product id, time; 30-day purge; admin-only aggregates | by hand | `app.py:recordActivity:148`, `purgeOldActivity:124`, `adminAnalytics:722`, `adminPurgeActivity:736` | `test_analytics.py` |
| Generic error pages 400/403/404/405/413/429/500 | by hand | `app.py:errorPage:189`, handlers `rateLimited:194`, `csrfRejected:200`, `httpError:210`, `serverError:218` | `test_error_pages.py` |
| Security headers (CSP 'self', XFO DENY, nosniff, Referrer-Policy, no-store) | by hand | `app.py:securityHeaders:232` | `testSecurityHeaders`, `testErrorPagesKeepSecurityHeaders` |

## 3. Bugs fixed (details in BUGFIXES.md)

| # | Finding | Commit |
|---|---|---|
| 1 | scrypt N=2^14,p=1 below the OWASP minimum, replaced by Argon2id; hand-written CSRF replaced by Flask-WTF | `7d29266` |
| 2 | Request limit equal to the image limit gave HTTP 413 for valid images under 2 MiB | `37ada37` |
| 3 | Werkzeug default error pages (framework fingerprint), plain-text 400, 500s not logged | `45062f2` |
| 4 | Lockout revealed which usernames exist (429 vs 200, own message, ~3 ms vs ~28 ms) | `3326eae` |
| 5 | Test temp-file leak wrote local paths into evidence (tests only) | `add14c7` |
| 13 | Check: state-changing routes POST-only + CSRF: no defect, guard tests added | `c97c7f6` |
| 14 | Check: no `next` redirect existed; added with local-path-only validation | `b99541d` |
| 6 | `Server: Werkzeug/3.1.9 Python/3.14.2` banner (ZAP 10036), fixed with a custom request handler | `b0110a7` |
| 7 | Lockout DoS: 5 wrong passwords from any IP locked the real user out; now counted per (username, IP) | `2481f76` |
| 8 | Hard 15-min lock and no defence against distributed guessing; now progressive delay + per-account ceiling | `cc52338` |
| 9 | No admin way to end a delay during an attack; audited "Unlock account" button | `9ad7f5f` |
| 10 | Demo seed script kept demo passwords in plain text in `instance/demo_accounts.txt`; now shown once, hash only | `0405ccd` |
| 11 | Failed registrations and a refused admin self-suspend wrote no security-log line | `3db68cd` |
| Bandit | B704 `Markup` in review renderer: false positive, `# nosec B704` with reason | `1cd0346` |
| Bandit | B105 throwaway password in the ZAP helper `zap/verify_sqli_alert.py`: false positive, `# nosec B105` with reason | `37954da` |

## 4. `Server: Werkzeug/x Python/x` banner (ZAP 10036)

**Status: applied in commit `b0110a7`** (BUGFIXES.md Fix 6). Evidence: `evidence/banner_before.txt` -> `Server: Werkzeug/3.1.9 Python/3.14.2`,
`evidence/banner_after.txt` -> `Server: ABC`; ZAP after the fix reports no 10036. The notes below are kept as written before the fix.

### Observed (real dev server, Werkzeug 3.1.9, Python 3.14.2, `GET /`)

| Variant | `Server` header(s) actually sent |
|---|---|
| Current app | `Werkzeug/3.1.9 Python/3.14.2` |
| Setting `resp.headers["Server"] = "ABC"` in `after_request` | `Werkzeug/3.1.9 Python/3.14.2` **and** `ABC`: two headers, banner still leaked |
| Custom `request_handler` overriding `version_string()` | `ABC` only |

Why the common `after_request` fix does not work: Werkzeug's `WSGIRequestHandler` inherits
`http.server.BaseHTTPRequestHandler.send_response()`, which always writes `Server: <version_string()>` before the
application's own headers. The banner has to be changed in the request handler, not in the Flask response.

ZAP usually reports this as the passive alert "Server Leaks Version Information via 'Server' HTTP Response Header
Field" (plugin 10036). Check the exact name and ID in your own scan output.

### The fix (add to `app.py`)

Import, next to the other imports:
```python
from werkzeug.serving import WSGIRequestHandler
```
Class, above `if __name__ == "__main__":`:
```python
# Hides "Werkzeug/x Python/x": the dev server builds the Server header from version_string(), not from the Flask response.
class GenericServerHandler(WSGIRequestHandler):
    def version_string(self):
        return "ABC"
```
Last line of the file, before -> after:
```python
app.run(host="127.0.0.1", port=5000, debug=False)
```
```python
app.run(host="127.0.0.1", port=5000, debug=False, request_handler=GenericServerHandler)
```

### The test (save as `tests/test_server_banner.py`)

Flask's test client never adds a `Server` header, so it cannot see this finding. The test starts a real server
on a random local port with a temporary database.
```python
# Server banner: the real Werkzeug dev server must not announce "Werkzeug/x Python/x".
import http.client
import logging
import threading
import unittest

from werkzeug.serving import make_server

from tests.helpers import BaseCase, shop


class ServerBanner(BaseCase):
    def serverHeaders(self):
        logging.getLogger("werkzeug").setLevel(logging.ERROR)          # no request lines in the test output
        server = make_server("127.0.0.1", 0, shop.app, request_handler=shop.GenericServerHandler)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            conn = http.client.HTTPConnection("127.0.0.1", server.server_port, timeout=5)
            conn.request("GET", "/")
            response = conn.getresponse()
            response.read()
            conn.close()
            return [value for key, value in response.getheaders() if key.lower() == "server"]
        finally:
            server.shutdown()
            server.server_close()
            thread.join(timeout=5)

    def testServerHeaderHidesVersions(self):
        headers = self.serverHeaders()
        self.assertEqual(headers, ["ABC"])                             # exactly one Server header, no versions
        self.assertNotIn("Werkzeug", " ".join(headers))
        self.assertNotIn("Python", " ".join(headers))


if __name__ == "__main__":
    unittest.main()
```
Pre-check I ran (in memory, app.py not changed): the same test **failed** against the current behaviour
(`['Werkzeug/3.1.9 Python/3.14.2'] != ['ABC']`) and **passed** with the handler above. Before the fix is applied,
`shop.GenericServerHandler` does not exist, so adding the test first gives an `AttributeError`. That is your
"before" evidence. After the fix it passes. Re-run ZAP to confirm the alert is gone.

Suggested BUGFIXES.md entry: Fix 6, found by ZAP, location `app.py` last line (`app.run(...)`), source OWASP WSTG-INFO-02
(Fingerprint Web Server) and OWASP HTTP Headers Cheat Sheet ("Server" header: remove or make it non-informative).

## 5. Requirement coverage

| Client requirement | How it is met | Evidence (test / file) |
|---|---|---|
| Search products | `index()` with `?q=` (max 100), parameterised `LIKE` with `%`/`_` escaped | `test_products.py` ProductListing |
| View product details | `productDetail()`; inactive products 404 except for the owner/admin | `testDetailPage`, `testInactiveProductHiddenFromCustomers` |
| Purchase (simulated, no payment) | `buy()` / `placeOrder()`: login, quantity 1-10, DB price, `BEGIN IMMEDIATE` | `test_checkout.py` |
| Review only after a recorded purchase | `hasPurchased()`; one review per user and product | `testNoPurchaseIsBlockedAndLogged`, `testOneReviewPerUserPerProduct` |
| Register + login before buying/reviewing | `loginRequired`, Argon2id, login throttling, CSRF | `test_security.py` AuthFlow, `test_login_throttle.py` |
| Upgrade to seller | POST `/become-seller` (CSRF) | `test_post_only.py` |
| Sellers list and edit only their own products | `productNew()`, `productEdit()` + `requireOwnerOrAdmin()` | `test_seller_products.py` |
| Sellers see transactions only for their products | `sellerSales()` filters `p.seller_id = ?` in SQL | `testSellerSeesOnlyOwnSales` |
| Admin manages users and listings, server-side, audited | `roleRequired("admin")`, suspend, activate/deactivate, `audit()` | `test_admin_products.py`, `testSuspendIsImmediateAndAudited` |
| Review formatting (bold, italics, lists) | hand-written `renderReview()` | `test_reviews.py` ReviewRenderer |
| Seller product images | `image_upload.py` + `productImage()` / `imageFile()` | `test_uploads.py` |
| Activity analytics with minimisation, retention, admin-only | `recordActivity()` (4 fields), 30-day purge, aggregates only | `test_analytics.py` |
| Offline Windows install | pinned `requirements.txt`, `wheels\` for cp312-cp314 win_amd64 | `evidence/offline_install_check.txt` |

## 6. Functional security tests (from the real runs)

Observed values are copied from `evidence/evidence_report.txt` (generated 2026-11-30 20:45, commit `b6186dd`, fresh
temporary DB) unless another file is named.

| Control | Test input | Expected | Observed | File:function |
|---|---|---|---|---|
| Password hashing | register "ev_newuser" | Argon2id with OWASP parameters | HTTP 302; hash parameters `$argon2id$v=19$m=19456,t=2,p=1` | `security.py:hashPassword` |
| Password policy | password "short" | rejected | HTTP 200, account not created | `security.py:validatePassword` |
| CSRF | POST /login without token | 400 | HTTP 400 | Flask-WTF `CSRFProtect`, `app.py:csrfRejected` |
| Progressive delay | 4 wrong passwords (3 free + 1), then the correct one | refused during the 2 s delay | 5th login with CORRECT password -> HTTP 429, not logged in | `app.py:loginWaitSeconds` |
| No username enumeration | same sequence, real vs unknown user | identical | real user HTTP 429, unknown user HTTP 429 | `app.py:login` (Fixes 4, 8) |
| Lockout DoS (attacker IP) | attacker IP fails repeatedly; victim uses another IP | victim not blocked | same account, other IP, correct password -> HTTP 302 | `app.py:login` (Fix 7) |
| Delay schedule | N failures from one IP (`evidence/fix08_login_delay_after.txt`) | 0,0,0 then 2^n s, cap 900 s | N=4 -> 2 s, N=6 -> 8 s, N=10 -> 128 s, N=13+ -> 900 s | `app.py:failureDelay` |
| Distributed guessing | 60 failures over 60 IPs, then a fresh IP (`fix08_login_delay_after.txt`) | delayed | HTTP 429 (before Fix 8: HTTP 302) | `app.py:loginWaitSeconds` |
| Admin unlock | admin POST unlock for a delayed user (`fix09_admin_unlock_after.txt`) | records cleared, audited | HTTP 302; rows 60 -> 0; audit `('unlock', 'user:2 rows:60')`; user login -> HTTP 302 | `app.py:adminUnlock` |
| Role check | guest and normal user -> /admin/users | redirect / 403 | guest -> 302 to /login?next=/admin/users; user -> 403 | `app.py:roleRequired` |
| Ownership | seller 2 edits seller 1's product | 403, unchanged | HTTP 403; name still 'Evidence Mug' | `app.py:requireOwnerOrAdmin` |
| SQL injection (search) | `?q=' OR 1=1 --` | treated as text | HTTP 200, no products listed | `app.py:searchProducts` |
| Input length | `?q=` of 101 chars | rejected | HTTP 400 | `app.py:index` |
| Price tampering | POST buy with `price_pence=1` | DB price used | order stored `[(1299,)]` | `app.py:placeOrder` |
| Stock integrity | buy 5 when 1 left | refused | stock stays 1 | `app.py:placeOrder` |
| Race condition | 5 threads buy the last item | exactly 1 order | 1 order, stock 0, 4 x out_of_stock (`test_checkout.py`) | `app.py:placeOrder` |
| Own-product purchase | seller buys own product | 403 | HTTP 403 | `app.py:placeOrder` |
| Review without purchase | POST review, no order | 403 | HTTP 403 | `app.py:review` |
| Stored XSS in review | `<script>`, `<img onerror>`, `javascript:` + `**Good**` | escaped, formatting kept | `<p><strong>Good</strong> &lt;script&gt;alert(1)&lt;/script&gt; &lt;img src=x onerror=alert(1)&gt; [x](javascript:alert(1))</p><ul><li><em>cheap</em></li></ul>` | `review_render.py:renderReview` |
| Fake image | `<script>` saved as fake.png | rejected | refused, logged `reason=bad_magic` | `image_upload.py:processImage` |
| Polyglot image | PNG + appended `<script>` | re-encoded clean | random 32-hex `.png` name; `<script>` in file: False | `image_upload.py:processImage` |
| Path traversal | GET `/images/..%2f..%2fapp.py` | 404 | HTTP 404 | `app.py:imageFile` |
| Rate limit | 11 logins in a minute | 11th = 429 | `[200 x10, 429]` | Flask-Limiter on `app.py:login` |
| Error handling | GET unknown page | generic page | HTTP 404, no "Werkzeug" in body | `app.py:httpError` |
| POST-only | GET /logout, /become-seller, /buy, /purge | 405 | all 405 | route definitions |
| Open redirect | `next=https://evil.com` | ignored | `Location: /` | `security.py:isSafeNext` |
| Analytics minimisation | inspect table, non-admin, purge | 5 columns, 403, old rows gone | columns created_at, event, id, product_id, user_id; 403; 0 old rows | `app.py:recordActivity`, `purgeOldActivity` |
| Server banner | GET / on real dev server | no versions | before `Werkzeug/3.1.9 Python/3.14.2`, after `ABC` (`evidence/banner_*.txt`) | `app.py:GenericServerHandler` |

## 7. Host and network controls

| Control | Configuration | How verified | Limitation |
|---|---|---|---|
| Loopback-only binding | `app.run(host="127.0.0.1", port=5000)` | final check found no `0.0.0.0` anywhere; Bandit B104 not raised | only reachable from the same machine |
| Debugger off | `debug=False` | final check; Bandit B201 not raised; error pages show no traceback (`test_error_pages.py`) | none |
| Server banner | `GenericServerHandler.version_string()` returns "ABC" | `banner_before/after.txt`, `test_server_banner.py`, ZAP baseline after | applies to the Werkzeug dev server only |
| Request size limit | `MAX_CONTENT_LENGTH` 2 MiB + 64 KiB | `test413`, `testOversizedRequestIs413` | per request, not per client |
| Rate limiting | Flask-Limiter `memory://`, per IP / per account | `test_rate_limits.py`, evidence report | resets on restart; not shared between processes |
| Secret key | 32 random bytes in `instance/secret_key`, git-ignored | `git ls-files` (final check) | stored unencrypted on disk |
| Cookies | HttpOnly, SameSite=Lax, 30-min lifetime | `testCookieFlags` | `Secure` is off (no HTTPS) |
| Security headers | CSP `'self'`, XFO DENY, nosniff, Referrer-Policy, no-store | `testSecurityHeaders`, ZAP baseline (no header alerts) | no HSTS (no HTTPS) |
| Dependency pinning / offline install | every package pinned, wheels in repo | `evidence/offline_install_check.txt` | wheels must be refreshed for security updates |
| Separation of data | DB, key, logs and uploads in `instance/` (git-ignored); uploads outside `static/` | `git ls-files`, `test_uploads.py` | no encryption at rest |

## 8. Static analysis (Bandit 1.9.4)

| Run | Command / scope | Result | Outcome | Evidence |
|---|---|---|---|---|
| 1 | `bandit -r . -x ./.venv,./tests,./wheels,./evidence,./portable`, 793 lines | 1 issue: **B704** `markupsafe_markup_xss`, CWE-79, Medium / High, `review_render.py:48` | **False positive**: all user text is `html.escape()`d before only fixed tags are added; renderer tests prove it. `# nosec B704` with reason | `evidence/bandit_run1.txt`, commit `1cd0346` |
| 2 | same | **No issues identified**; 1 skipped by `#nosec B704` | clean | `evidence/bandit_run2.txt`, commit `3d239ce` |
| 3 | same command, 1,076 lines (the ZAP helper scripts in `zap/` were added after run 2) | before triage: 1 issue, **B105** `hardcoded_password_string`, CWE-259, Low / Medium, `zap/verify_sqli_alert.py:19`. After: **no issues**; 2 skipped by `#nosec` (B704, B105) | **False positive**: throwaway password for an account the helper creates in its own temporary database; never a real account. `# nosec B105` with reason | `evidence/bandit_run3.txt`, commit `37954da` |

## 9. Dynamic analysis (ZAP 2.17.1)

| Scan | Target / identity | Type | High | Medium | Low | Info | Key result | Evidence |
|---|---|---|---|---|---|---|---|---|
| Baseline before fix | real `python app.py`, guest | spider + passive | 0 | 0 | 1 | 2 | **10036** Server header `Werkzeug/3.1.9 Python/3.14.2` (true finding); 10112 session cookie (info); 10031 x5 (false positive) | `evidence/zap_baseline_before.md` |
| Baseline after fix | real `python app.py`, guest | spider + passive | 0 | 0 | **0** | 3 | 10036 gone (Server: ABC); 10111, 10112, 10031 informational | `evidence/zap_baseline_after.md` |
| Authenticated active (run 1, before Fixes 7-9) | isolated test instance, `zap_customer` + `zap_seller` (browser login via headless Edge) | spider + **active** (Default Policy) | 1 | 0 | 0 | 4 | **40018** SQL Injection x3 (login `username`/`password`, product `stock`): verified **false positive**; 10031 x7 false positive; 10104, 10111, 10112 informational; 0 HTTP 500 | `evidence/zap_active_auth.md`, `zap_sqli_verification.txt`, `zap_active_auth_session_check.txt` |
| Authenticated active (re-run after Fixes 7-9) | same plan, fresh test instance | spider + **active** (Default Policy) | 1 | 0 | 0 | 5 | **40018** x4 (edit `price`, upload filename, review `body`, product `description`): verified **false positive**, the difference comes from state the first request wrote; **10058** GET for POST on /login: false positive (GET never logs in); 10031 x7, 10104, 10111, 10112 informational; 0 HTTP 500 | `evidence/zap_active_auth_after.md`, `zap_sqli_verification.txt`, `zap_active_auth_after_session_check.txt` |

- Every alert's triage, with URL, parameter, verdict and justification, is in BUGFIXES.md, section "ZAP authenticated active scan".
- The authenticated scan really was logged in: 1 `login_ok` per account, then 2,771 security events as the customer and 558
  as the seller (`evidence/zap_active_auth_session_check.txt`).
- No real issue was found by either active scan. The re-run after Fixes 7-9 confirms that the login-throttling changes added no new finding.
  The one real ZAP finding (10036) was fixed and verified by the baseline after the fix.
- Mapping to OWASP Top 10:2025: 10036 -> A02:2025 - Security Misconfiguration; 40018 (tested, not present) -> A05:2025 - Injection;
  10031 (tested, not present) -> A05:2025 - Injection (XSS); session/authentication alerts -> A07:2025 - Authentication Failures (informational).

## 10. Figure list

| Figure | Content | Caption (what it proves) | Report section |
|---|---|---|---|
| Figure 1 | Diagram: architecture with trust boundaries (spec in section 11) | Shows where untrusted input enters (browser -> Flask) and which server-side control handles it before data reaches SQLite or the file system. | Design / architecture |
| Figure 2 | Diagram: review and checkout flows (spec in section 11) | Shows every check a review or purchase passes, in order, and which ones reject with 403/400/redirect. Authorisation is server-side, not hidden buttons. | Implementation of controls |
| Figure 3 | Screenshot S1+S2: `zap_baseline_before.html` summary + 10036 detail | ZAP found one Low finding: the Server header disclosed `Werkzeug/3.1.9 Python/3.14.2`. | Testing: dynamic analysis (finding) |
| Figure 4 | Screenshot S3: `zap_baseline_after.html` summary | After Fix 6 the same scan reports Low 0 and no 10036. The fix is verified by the tool that found the issue. | Testing: fix verification |
| Figure 5 | Screenshot S4+S5: `zap_active_auth.html` summary and alert list | Result of the authenticated active scan of customer and seller areas; each alert is triaged in section 9. | Testing: authenticated active scan |
| Figure 6 | Screenshot S6: one alert detail from `zap_active_auth.html` | The URL, parameter and attack behind a triage decision (evidence, not opinion). | Testing: triage |
| Figure 7 | Screenshot: `evidence/bandit_run1.txt`, `bandit_run2.txt` and `bandit_run3.txt` | Static analysis: one B704 finding, triaged as a false positive, then a clean re-run; run 3 adds the B105 triage for a test helper. | Testing: static analysis |
| Figure 8 | Screenshot: terminal ending `Ran 207 tests ... OK` (`evidence/test_run_39_report_facts_refresh.txt`) | All positive, rejection and boundary tests pass on the final code. | Testing: unit tests |
| Figure 9 | Screenshot: `evidence/banner_before.txt` next to `banner_after.txt` | The real dev server's Server header before (`Werkzeug/3.1.9 Python/3.14.2`) and after (`ABC`). | Fix 6 |
| Figure 10 | Screenshot: product page with a review showing **bold**, *italic*, a list and an escaped `<script>` | The hand-written renderer keeps formatting while showing attack text as harmless text. | Review sanitiser |

## 11. Diagram specifications (for draw.io)

### Figure 1: Architecture and trust boundaries

Boxes (left to right). Use dashed rectangles for trust boundaries.

1. **[Browser - UNTRUSTED]** Customer / Seller / Admin. Sends: forms, query strings, cookies, uploaded files.
2. Dashed boundary **TB1: Network edge (127.0.0.1 only, HTTP)** around box 3.
3. **[Werkzeug dev server]** `GenericServerHandler` (Server: ABC), `MAX_CONTENT_LENGTH` 2 MiB + 64 KiB -> 413.
4. Dashed boundary **TB2: Application** around boxes 5-9.
5. **[Flask-Limiter]** login 10/min/IP, register 5/h/IP, review 5/h, upload 10/h -> 429.
5b. **[Login throttle (hand-written)]** `login_failures` per (username, IP): 3 free, then 2^n s (cap 15 min) -> 429; 50/hour per account -> all IPs wait; admin unlock.
6. **[CSRFProtect (Flask-WTF)]** every POST -> 400 if token missing or invalid.
7. **[loadUser]** reload user from DB each request; suspended -> session cleared.
8. **[Authorisation (hand-written)]** `loginRequired`, `roleRequired`, `requireOwnerOrAdmin`, `hasPurchased`.
9. **[Validation + output]** WTForms validators; Jinja2 auto-escape; `renderReview` (escape-first); generic error pages; security headers.
10. Dashed boundary **TB3: Data stores (instance/, git-ignored)** around boxes 11-14.
11. **[SQLite shop.db]** parameterised queries only; `BEGIN IMMEDIATE` checkout.
12. **[uploads/]** random 32-hex `.png` names, outside `static/`.
13. **[security.log]** cleaned one-line events (no passwords or tokens).
14. **[secret_key]** 32 random bytes.
15. **[Pillow pipeline]** (between box 9 and box 12): magic bytes -> pixel limit -> `verify()` -> re-encode PNG.

Arrows:
- Browser -> dev server: "HTTP request (untrusted)"
- dev server -> Flask-Limiter -> CSRFProtect -> loadUser -> Authorisation -> Validation (one chain, labelled "every request")
- Validation -> SQLite: "parameterised SQL"
- Validation -> Pillow pipeline -> uploads/: "image bytes"
- every control box -> security.log: dotted arrow "logEvent"
- uploads/ -> `imageFile` route -> Browser: "regex-checked name, send_from_directory, image/png, nosniff"
- dev server -> Browser: "response + CSP, XFO DENY, nosniff, no-store"

### Figure 2: Review and checkout flows (every check marked)

Two vertical swimlanes. Diamonds are checks; the rejection result is on the "no" branch.

**Lane A: Review (POST /product/<id>/review)**
1. Start: "Customer submits review"
2. Diamond: "Under 5 reviews/hour?" -> no: **429** + `rate_limited` log
3. Diamond: "Valid CSRF token?" -> no: **400** + `csrf_reject`
4. Diamond: "Logged in?" -> no: **302 to /login**
5. Diamond: "Product exists and active?" -> no: **404**
6. Diamond: "Order exists for this user + product?" -> no: **403** + `review_blocked reason=no_purchase`
7. Diamond: "1-2000 chars after trim?" -> no: flash + `review_blocked reason=invalid`
8. Diamond: "First review by this user for this product? (UNIQUE)" -> no: flash + `review_blocked reason=duplicate`
9. Box: "Store raw text (parameterised INSERT)"
10. Box: "On display: renderReview = html.escape ALL -> add only <p><strong><em><ul><li>, no attributes"

**Lane B: Checkout (POST /product/<id>/buy)**
1. Start: "Customer clicks Buy"
2. Diamond: "Valid CSRF token?" -> no: **400**
3. Diamond: "Logged in?" -> no: **302 to /login**
4. Box: "Ignore any price/total/seller_id fields; log `checkout_tamper` if present"
5. Diamond: "Quantity integer 1-10?" -> no: flash + `checkout_rejected reason=bad_quantity`
6. Box: "BEGIN IMMEDIATE (write lock)"
7. Diamond: "Product exists and active?" -> no: rollback, **404**
8. Diamond: "Buyer is not the seller?" -> no: rollback, **403** + `forbidden reason=own_product`
9. Diamond: "UPDATE ... SET stock = stock - q WHERE stock >= q -> rowcount = 1?" -> no: rollback, flash + `checkout_rejected reason=out_of_stock`
10. Box: "INSERT order with price_pence read from the DB"
11. Box: "COMMIT; log `purchase`; record analytics `purchase`"

## 12. References (APA 7th)

Bandit Developers. (n.d.). *B105: hardcoded_password_string* (Version 1.9.4) [Software documentation]. PyCQA. https://bandit.readthedocs.io/en/1.9.4/plugins/b105_hardcoded_password_string.html

Bandit Developers. (n.d.). *B704: markupsafe_markup_xss* (Version 1.9.4) [Software documentation]. PyCQA. https://bandit.readthedocs.io/en/1.9.4/plugins/b704_markupsafe_markup_xss.html

Clark, J. A., & Pillow Contributors. (n.d.). *Pillow (PIL fork) documentation* (Version 13.0.0) [Software documentation]. https://pillow.readthedocs.io/

Information Commissioner's Office. (n.d.-a). *Principle (c): Data minimisation*. https://ico.org.uk/for-organisations/uk-gdpr-guidance-and-resources/data-protection-principles/a-guide-to-the-data-protection-principles/data-minimisation/

Information Commissioner's Office. (n.d.-b). *Principle (e): Storage limitation*. https://ico.org.uk/for-organisations/uk-gdpr-guidance-and-resources/data-protection-principles/a-guide-to-the-data-protection-principles/storage-limitation/

OWASP Foundation. (2025). *OWASP Top 10:2025*. https://top10.owasp.org/2025/
- Categories used in this report, with their exact names: A01:2025 - Broken Access Control; A02:2025 - Security Misconfiguration;
  A03:2025 - Software Supply Chain Failures; A04:2025 - Cryptographic Failures; A05:2025 - Injection;
  A06:2025 - Insecure Design; A07:2025 - Authentication Failures; A08:2025 - Software or Data Integrity Failures;
  A09:2025 - Security Logging and Alerting Failures; A10:2025 - Mishandling of Exceptional Conditions.

OWASP Foundation. (n.d.-a). *Authentication cheat sheet*. OWASP Cheat Sheet Series. https://cheatsheetseries.owasp.org/cheatsheets/Authentication_Cheat_Sheet.html

OWASP Foundation. (n.d.-b). *Cross-site request forgery prevention cheat sheet*. OWASP Cheat Sheet Series. https://cheatsheetseries.owasp.org/cheatsheets/Cross-Site_Request_Forgery_Prevention_Cheat_Sheet.html

OWASP Foundation. (n.d.-c). *Cross site scripting prevention cheat sheet*. OWASP Cheat Sheet Series. https://cheatsheetseries.owasp.org/cheatsheets/Cross_Site_Scripting_Prevention_Cheat_Sheet.html

OWASP Foundation. (n.d.-d). *Error handling cheat sheet*. OWASP Cheat Sheet Series. https://cheatsheetseries.owasp.org/cheatsheets/Error_Handling_Cheat_Sheet.html

OWASP Foundation. (n.d.-e). *File upload cheat sheet*. OWASP Cheat Sheet Series. https://cheatsheetseries.owasp.org/cheatsheets/File_Upload_Cheat_Sheet.html

OWASP Foundation. (n.d.-f). *HTTP headers cheat sheet*. OWASP Cheat Sheet Series. https://cheatsheetseries.owasp.org/cheatsheets/HTTP_Headers_Cheat_Sheet.html

OWASP Foundation. (n.d.-g). *Logging cheat sheet*. OWASP Cheat Sheet Series. https://cheatsheetseries.owasp.org/cheatsheets/Logging_Cheat_Sheet.html

OWASP Foundation. (n.d.-h). *Password storage cheat sheet*. OWASP Cheat Sheet Series. https://cheatsheetseries.owasp.org/cheatsheets/Password_Storage_Cheat_Sheet.html

OWASP Foundation. (n.d.-i). *Query parameterization cheat sheet*. OWASP Cheat Sheet Series. https://cheatsheetseries.owasp.org/cheatsheets/Query_Parameterization_Cheat_Sheet.html

OWASP Foundation. (n.d.-j). *Unvalidated redirects and forwards cheat sheet*. OWASP Cheat Sheet Series. https://cheatsheetseries.owasp.org/cheatsheets/Unvalidated_Redirects_and_Forwards_Cheat_Sheet.html

Pallets. (n.d.). *Flask documentation* (Version 3.1.x) [Software documentation]. https://flask.palletsprojects.com/en/stable/

Saifee, A.-A. (n.d.). *Flask-Limiter documentation* (Version 4.1.1) [Software documentation]. https://flask-limiter.readthedocs.io/

Schlawack, H. (n.d.). *argon2-cffi: Argon2 for Python* (Version 25.1.0) [Software documentation]. https://argon2-cffi.readthedocs.io/

Temoshok, D., Fenton, J., Choong, Y.-Y., Lefkovitz, N., Regenscheid, A., Galluzzo, R., & Richer, J. (2025). *Digital identity guidelines: Authentication and authenticator management* (NIST Special Publication 800-63B-4). National Institute of Standards and Technology. https://doi.org/10.6028/NIST.SP.800-63b-4

WTForms Developers. (n.d.). *Flask-WTF documentation* (Version 1.3.0) [Software documentation]. https://flask-wtf.readthedocs.io/

ZAP Development Team. (n.d.-a). *Automation framework* [Software documentation]. Checkmarx. https://www.zaproxy.org/docs/automate/automation-framework/

ZAP Development Team. (n.d.-b). *HTTP server response header (alert 10036)*. Checkmarx. https://www.zaproxy.org/docs/alerts/10036/

ZAP Development Team. (n.d.-c). *User controllable HTML element attribute (potential XSS) (alert 10031)*. Checkmarx. https://www.zaproxy.org/docs/alerts/10031/

Notes on the references:
- Checked against the live pages on 2026-11-30: the OWASP Top 10:2025 names, the NIST title, authors, date (July 2025)
  and DOI, the ICO page titles and URLs, and the ZAP 10036/10031 titles. The OWASP Password Storage figures were
  checked earlier (BUGFIXES.md Fix 1).
- **Not verified word for word:** the exact NIST sentence for the 15-character minimum. The code follows SP 800-63B-4
  section 3.1.1.2 (password verifiers): 15 characters when a password is the only factor, and a maximum of at least 64.
  Check the wording and page number in the PDF before quoting it.
- The OWASP Cheat Sheet pages have no publication date, hence "n.d.". Add "Retrieved [date]" if your marker requires it.
  The suffixes -a to -j follow APA ordering by title. Author names for the library documentation are the maintainers
  listed on each project page; check them if your marker requires exact authors.

