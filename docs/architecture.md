# VÆLTHARA Platform Architecture

## Direction

Begin with a framework-free, static frontend that can be deployed independently.
Keep the API and database separate so the public prototype does not need
credentials, a server process, or a database. When server-backed features are
introduced, use Django for its maintained authentication, permission system,
ORM, migrations, and administrative interface. Use SQLite for local development
and PostgreSQL for production.

The frontend must treat all browser-delivered content as public. It may show
approved character, location, lore, publication, and preview data, but must not
contain secrets, private account information, unreleased lore, full paid
editions, or any trusted purchase state.

## Planned layout

```text
docs/
  architecture.md
frontend/
  assets/
    images/
    video/
  css/
  js/
backend/
  config/
  apps/
    core/
    characters/
    lore/
    world/
    publications/
    accounts/
    community/
    orders/
tests/
  frontend/
  backend/
```

The existing trailer page and source assets remain in place. The homepage may
use a copy of the trailer and title artwork under `frontend/assets/` so the
static site remains self-contained when deployed separately. Keep the original
source files untouched and avoid copying unrelated large media.

## Implemented content management

The Django backend now provides staff-only administration for characters,
locations, lore, publications, public preview pages, replaceable trailer assets,
and private edition uploads. Create an administrator interactively with
`python manage.py createsuperuser`; no credentials are stored in the repository.
Staff access is controlled by Django's model permissions and groups.

The public API is read-only. Character, location, lore, and publication records
are returned only when published; restricted lore and character editorial notes
are never serialized. Preview pages require their own publication flag.
Purchases are always unavailable in this phase. Full-edition PDFs use a
separate storage root outside the public media directory and have no public
download URL or delivery endpoint.

The static website continues to use its checked-in public JSON by default. To
use live CMS content, set the `content-api-base` meta tag on each page to the
backend's HTTPS origin and configure `CONTENT_CORS_ALLOWED_ORIGINS` with the
exact static-site origin. Public CMS endpoints remain read-only and
credential-free.

Reader accounts and community features are implemented separately from the
public CMS:

- Registration uses a verified email address before an account can sign in.
  Login uses Django sessions, CSRF-protected writes, password validation, and
  rate limits. Account APIs never serialize email addresses.
- Reader profiles appear publicly only after explicit opt-in. The public
  directory exposes display name and biography only.
- Fan theories, discussions, and comments are private until staff approve
  them. Readers can change one character vote; published polls allow one vote
  per reader.
- Newsletter and release-notification preferences use double opt-in. Addresses
  remain private; automated release mailouts are not yet implemented.

For cross-origin account, community-write, and newsletter requests, configure
`AUTH_CORS_ALLOWED_ORIGINS` and `CSRF_TRUSTED_ORIGINS` with the exact HTTPS
frontend origin (scheme and host). These routes allow credentialed
`GET`/`POST`/preflight requests only from that allowlist. Configure SMTP through
environment variables (`EMAIL_HOST`, `EMAIL_PORT`, `EMAIL_HOST_USER`,
`EMAIL_HOST_PASSWORD`, `EMAIL_USE_TLS`, and `DEFAULT_FROM_EMAIL`); local debug
uses the console email backend by default. In production, auth-origin
configuration enables secure cross-site cookies, but browser third-party-cookie
policies may still block them. Prefer a same-site frontend/API deployment or a
same-origin proxy where possible.

Local setup (PowerShell, from `backend/`):

```powershell
python -m pip install -r requirements.txt
$env:DJANGO_DEBUG = "1"
$env:DJANGO_SECRET_KEY = (python -c "import secrets; print(secrets.token_urlsafe(50))")
python manage.py migrate
python manage.py import_prototype_content
python manage.py createsuperuser
python manage.py runserver
```

For production, set `DJANGO_SECRET_KEY`, `DJANGO_ALLOWED_HOSTS`, database
configuration, and public/private media roots through deployment environment
configuration; keep `DJANGO_DEBUG` disabled and terminate HTTPS at a trusted
proxy. Configure any forwarded-protocol handling only when the proxy is known
to strip untrusted forwarding headers. Keep `.private-media/` inaccessible to
the web server and outside all public/static roots.

## Responsibilities

- `frontend/`: accessible, responsive, static HTML, CSS, and lightweight
  JavaScript. Public data is approved for release; no credentials or private
  content. The character seed data contains only proposed names, titles, and
  classifications; never add unpublished lore or restricted fields to public
  JSON files.
- `backend/config/`: Django settings, URL routing, and environment-specific
  configuration.
- `backend/apps/core/`: shared upload validation, storage boundaries, health
  checks, CORS allowlisting, and trailer configuration.
- `backend/apps/characters/`, `lore/`, and `world/`: editable canon and public
  read models. Unreleased or restricted records must be filtered server-side
  before responses are serialized.
- `frontend/data/`: public static seed content only. Placeholder map positions
  are not canonical geography; lore files must never contain restricted or
  unreleased material.
- `backend/apps/publications/`: publication metadata, preview-page access, and
  release state. Public preview assets are separate from private PDF editions.
  The initial comic remains `IN DEVELOPMENT`; no purchase is offered until a
  finished edition and provider are configured.
- `backend/apps/accounts/` and `community/`: authenticated reader accounts,
  role checks, moderation, and privacy-preserving public profiles.
- `backend/apps/orders/`: future provider integration and server-side order
  verification only; never accept browser assertions as proof of payment.
- `tests/`: focused frontend and backend behavior tests. App-specific Django
  tests may live alongside their app as the backend is implemented.

## Security and deployment boundaries

- Deploy the static frontend and backend independently; configure the frontend
  to use an explicit API origin when an API exists.
- Keep account and community writes behind exact-origin credentialed CORS,
  CSRF validation, authentication, rate limiting, and staff moderation.
  Newsletter opt-ins are not active until confirmed; release notifications
  currently store preferences only and do not send release mail. Configure a
  shared cache in multi-worker production deployments so rate limits apply
  across workers; local development uses Django's in-process default cache.
- Keep secrets in deployment environment configuration, never in frontend
  files or committed source. Django admin uses CSRF middleware, secure session
  cookie settings, Argon2 password hashing, login attempt throttling, input
  validation, and security headers. Production HTTPS, host, CORS, proxy, and
  storage settings still require deployment-specific configuration and testing.
  HSTS is enabled for the current host, but subdomain coverage and browser preload
  are intentionally not enabled until every subdomain and its HTTPS policy are
  known. The production security check will warn about those two choices.
  Image uploads are decoded and dimension-checked; MP4/PDF uploads receive
  size, extension, MIME, and signature checks, not malware scanning or media
  re-encoding.
- Use Django permissions and server-side authorization for every administrative
  or moderation action. Public APIs return only approved public fields.
- Store full digital editions outside the public static root. Release them only
  after server-side order verification; preview pages are a separate,
  intentionally public asset set.
- `frontend/assets/previews/` is for explicitly approved public sample pages
  only. Never place a full paid edition in the static frontend.
- Use a hosted checkout from an established commerce provider. Verify signed
  webhooks server-side; do not process or store card details.
- Treat character names and titles as proposed material. Backstories, powers,
  appearances, relationships, and historical events remain editable and
  unapproved until an administrator publishes them.

The controls listed here are an implementation baseline, not a security
certification. Production configuration, deployment isolation, and appropriate
security testing are still required before making security claims.
