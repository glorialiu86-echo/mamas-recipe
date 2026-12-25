# Single-host deployment rehearsal

Planned origin **https://mama.spectrumlab.tech**. Set HOSTS=mama.spectrumlab.tech for that host. No DNS or deployment changes are made by this repository.

Target one small Linux host with Python 3.13, SQLite on a persistent local disk, systemd, and Caddy terminating TLS. No remote model service, object store, analytics or subscription. The included templates are for review before launch. Do not expose the development server.

## Before opening registration

1. Obtain operator approval for publication, domain, cost, content terms, moderation contact and retention schedule. Confirm a tested way for a contributor to request removal or appeal outside the login flow. Confirm photo rights and first-family consent separately.
2. Install the checkout under /srv/mamas-recipe as read-only application code. Create an unprivileged system account mama. Create /var/lib/mamas-recipe owned by mama with mode 0700. Set up the venv and install requirements as in the README. Keep the database and backups outside the checkout.
3. Write /etc/mamas-recipe.env, readable only by the operator and service. Set SECRET_KEY to a fresh long random value, HOSTS to the exact hostname, and DATABASE to /var/lib/mamas-recipe/album.sqlite3. Leave LOCAL_DEV unset. Set DOMAIN in the Caddy service environment to the same hostname. Bind the app only on loopback. The proxy must overwrite incoming forwarding headers. Restrict admin access at the proxy or VPN.
4. With the service environment loaded, collect static files as the release owner, then run migrations, check --deploy and createsuperuser as mama. Use the management commands below. Configure ops/mamas-recipe.service and ops/Caddyfile, validate them on the target host, then start only with launch approval. Verify TLS, host rejection, cookies, and signup through the real proxy. HSTS is limited to this host. Django warnings W005 and W021 remain intentional until the domain owner confirms subdomain coverage and preload.
5. Monitor disk use and memory. The app caps photos at 10 MB / 24 MP. Public views serve processed JPEGs. The private database includes originals and may contain location metadata. Each new upload also stores two rendered versions of the same image for standard and warm viewing. Text-only edits reuse the photo. Proxy caps request bodies at 12 MB. One worker provides a process-local POST limit. Add edge limits and review signup volume before increasing the worker count. No automatic scaling or paid external APIs.
6. Use /admin/ for reports. Inspect the public page and version, match letter IDs, hide a book or note while reviewing, record resolution, and restore when appropriate. Account deactivation restricts login without automatically erasing family work. Avoid forwarding sensitive details. Recheck the contact path for reports when a book is no longer public. Password recovery requires operator-assisted identity verification in this build. Do not request anyone's password.

```sh
.venv/bin/python manage.py collectstatic --noinput
.venv/bin/python manage.py migrate
.venv/bin/python manage.py check --deploy
.venv/bin/python manage.py createsuperuser
```

## Recovery

Run `.venv/bin/python ops/snapshot.py /protected/backups/unique-name.sqlite3` with DATABASE set before upgrades and on the operator’s backup schedule. The destination must be new. Keep an encrypted off-host copy with restricted access. Back up the environment separately. Test restore regularly on an isolated host, with outbound traffic disabled and no public proxy.

To roll back, stop writes, snapshot the current state, restore the compatible code release and its corresponding database to a fresh private path, and point DATABASE there. Check integrity and migration status, verify sample private/public boundaries and permissions before restoring traffic. Reapply any withdrawals or removals after the snapshot. Do not discard intervening contributions.

## Family mail

Requests start at a public recipe. A requesting family can invite up to five different families per rolling day. Only a preset reason is delivered. One record covers both directions across all versions. Pending requests close upon withdrawal of the source book. Already accepted correspondence stays independent of recipe publication. Either side can end it permanently. Past letters remain visible to the participants. There is no public message feed or email notification.

The database and backups contain private letters in plaintext. Restrict operational access accordingly. In the admin interface, Letter reports show only the reported body and sending family. Match the sender to the correct account before acting, especially if family display names repeat. Neither full inboxes nor unrelated letters are registered in admin. Review the retention and contact policy before opening the service.


## Upgrading family albums

Back up the database before applying migration 0006. Stop old workers during migration. This data split has no automatic reverse migration. Legacy story text moves into private memories and the corresponding translation row leaves the recipe. When the previous translation rows cannot be unambiguously mapped they are omitted. Existing covers start private and require a separate approval for their new independent link. A household can review them in the album. Backups contain private photos, stories and correspondence.

## Home page draws

Migration 0007 starts the aggregate front placement counter at zero for all dishes. It records server placement on a fresh home GET, not actual reading, clicks or a visitor identifier. Only a random token and a list of dish IDs are needed for pagination. The order lives in the single worker’s separate bounded local cache for up to 30 minutes. A restart, expiry or eviction causes a fresh draw. Visibility is always rechecked. If moving to multiple workers, share this cache to keep pagination consistent.
