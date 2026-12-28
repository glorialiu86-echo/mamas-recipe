# Single-host deployment rehearsal

Independent, noncommercial project. The operator supplies a separately registered domain. No company subdomain, login service, API gateway, analytics, shared database, media bucket, backup key or billing credentials. The example host is deliberately invalid. No DNS changes, purchases or deployment are performed by this repository.

Use one existing Linux host with Python 3.13, local SQLite, systemd and Caddy. Read the [storage comparison](storage.md) and [regional release checks](regions.md) before choosing a provider.

## Returning family archives

Follow the [family archive runbook](family-archive.md) for private per-household ZIPs, capacity planning, closure notices and failed delivery. Never send an operator snapshot to a family.

## Email verification

The Singapore preview uses the [dedicated mail socket](../ops/preview/mail.md). Set SIGNUP_MAIL_SOCKET=/run/mama-mail.sock on the isolated web worker. Keep one worker with the local cache. The SMTP credentials belong to the delivery service alone. Test with an authorized inbox before relying on registration. An unavailable mail service blocks new registrations. Existing users can still sign in.

## Before opening registration

**Public launch is blocked until [mainland acceptance](mainland.md) passes.** Use an isolated, access-controlled rehearsal with synthetic data for the field runs. The public systemd unit requires a reviewed /etc/mamas-recipe.release.json and the matching MAMA_REVISION and MAMA_ROUTING in /etc/mamas-recipe.env on every start. Keep the public socket disabled until approval. Never place raw field evidence in the service directory.

1. Obtain operator approval for publication, domain, cost, content terms, moderation contact and retention schedule. Confirm a tested way for a contributor to request removal or appeal outside the login flow. Confirm photo rights and first-family consent separately.
2. Install read-only code and venv under /srv/mamas-recipe. Give the dedicated mama-recipe user and group no login or company groups. Create /var/lib/mamas-recipe with private db and media subdirectories owned by that user and mode 0700. The shared-host service preflight requires two private, separately mounted capped filesystems with at most 4 GiB for db including journals and 6 GiB for disk media. Keep at least 5 GB free on the host. If the host lacks project quotas, use bounded dedicated volumes on existing disk. Mount with nodev,nosuid,noexec. Run preflight as the service user before starting. In bucket mode only the db mount is required. Database connections cap SQLite pages at 2 GB by default. Disk checks alone cannot enforce quotas. Check cgroup limits including 384 MiB RAM, 60% of a core and 48 tasks. Shared kernel, root and the TLS proxy remain trusted. Do not co-host if operators cannot accept that trust.
3. Set /etc/mamas-recipe.env root-only mode 0600 with unique SECRET_KEY, HOSTS set to the single independent hostname, DATABASE=/var/lib/mamas-recipe/db/album.sqlite3 and PHOTO_ROOT=/var/lib/mamas-recipe/media. Leave LOCAL_DEV unset. Set MAMA_DOMAIN in Caddy to that exact host. Restrict /admin/ at the edge. Do not log request bodies, signed URLs or cookies. Confirm proxy overwrites forwarding headers and accepts only the correct host.
4. Collect static files as the release owner. Run migrations, deploy checks and createsuperuser as mama-recipe with the service environment. Validate both systemd units and the Caddy snippet on the target. Only after launch approval enable mamas-recipe.socket. Caddy alone receives group access to the socket. Gunicorn inherits its listener from systemd. Verify TLS, registration and host rejection. HSTS covers just this host, pending owner review of W005 and W021.
5. The proxy body limit is 12 MB. Monitor the one-worker POST limit, registration, object requests, write contention and bytes. Set independent traffic limits and spending alerts before wider use. Stop intake at capacity. Do not enable automatic expansion.
6. Use /community/ for case decisions and appeals. Reserve /admin/ for legacy reports, individual disclosed letters, expiring steward grants and emergency operator action. See [community procedures](community.md). Account deactivation restricts login without automatically erasing family work. Avoid forwarding sensitive details. Recheck the contact path for reports when a book is no longer public. Password recovery requires operator-assisted identity verification in this build. Do not request anyone's password.

```sh
.venv/bin/python manage.py collectstatic --noinput
.venv/bin/python manage.py migrate
.venv/bin/python manage.py check_ingredients
.venv/bin/python manage.py review_load --preflight
.venv/bin/python manage.py check --deploy
.venv/bin/python manage.py createsuperuser
```

## Concurrent photo uploads

The sample unit uses one threaded worker. Large originals from the no-script disk fallback share one in-process lock during decode, filter and resizing. The guard does not cover other worker processes. The usual browser upload path still checks bounded JPEGs independently. If all request threads are occupied, other requests can queue.

On glibc the service sets `MALLOC_ARENA_MAX=1` and `MALLOC_MMAP_THRESHOLD_=131072` for this application only. Test the pair with the image lock before changing the worker count or memory budget. The same lock alone exhausted a 320 MiB isolated test unit under repeated synthetic PNG uploads. Other allocators may ignore these settings.

Rehearse on an isolated database and private volume with synthetic data. Run `python manage.py test kitchen.test_media kitchen.browser_direct` in local test mode. Then post one photo per family simultaneously to separate private albums, alternating 5712 × 4284 transparent PNG and 4000 × 2000 WebP across repeated rounds. Check each redirect, the resulting family and photo visibility, response times and the service cgroup's memory.peak and memory.events counters. A worker restart, missing record, visibility change or out-of-memory event fails the run. Also check batch sizes and competing traffic before setting public capacity.

## Recovery

Run migrations only after a backup. Migration 0008 irreversibly removes original blobs and moves compressed images out of SQLite. For old releases run `python ops/snapshot.py /protected/unique.sqlite3` with DATABASE set. Stop writers, leave PHOTO_BUCKET empty and use an empty dedicated PHOTO_ROOT during migration. Check media and DB integrity before switching. Restore old code and its snapshot on failure. Respect retention deadlines for old originals, journals and snapshots.

For a portable backup, stop socket and worker, pause cleanup and let upload grants expire. Use an independent backup operator, read-only source credentials, an encrypted off-host target with a separate quota and key, no app access and restricted retention. Store configuration and secrets separately. The tool produces plaintext, so only run on a protected mount. It accepts a new directory and verifies object lengths, source and destination hashes, SQLite integrity and references. Only claimed media are copied. Do not use an interrupted package. Verify the manifest against a trusted copy. A checksum alone cannot authenticate a backup.

```sh
python ops/portable.py export /protected/new-package
python ops/portable.py verify /protected/new-package
python ops/portable.py restore /protected/new-package /protected/new-recovery
```

Run restore on an authenticated offline package using a new path outside the backup. It builds a private working tree containing `db/album.sqlite3` and `media/`. It checks the copied bytes against the manifest and verifies the database before and after removing login sessions, unfinished upload reservations and retired photo records. A recorded upload digest also checks the unfiltered compressed photo. Earlier images without a digest and derivative images have only the backup manifest for comparison. Corrupt or linked media fail the restore. Unlisted extra files stay behind. An existing destination is never reused. Discard an interrupted working tree, even if it looks complete.

After restoring the database and media, run `python manage.py prepare_covers` under the app account with the recovered settings before opening traffic. The private comic derivatives in `PHOTO_ROOT/comic-v1` are rebuilt from the archived photo and mask. Repeating the command skips existing derivatives.

Keep the package read-only. Transfer the recovered database and media tree to empty, separately capped locations under the app account. Use the recovered `media/` as PHOTO_ROOT, preserving the relative paths under it. Leave PHOTO_BUCKET empty. Start privately with matching code, no outbound traffic, fresh application secret and invalidated sessions. Reconcile withdrawals and deletions since the snapshot. An older snapshot can still contain a subsequently deleted story or photo. Test both public and private access before routing visitors. To change providers, copy only photos/ into an empty private bucket with the same keys, JPEG type and private no-store metadata. Re-export with read access and compare media hashes before switching. Never overwrite a live tree. Hold the old source read-only until acceptance. Full exports are for small deployments or moves. For large collections use incremental encrypted object backups, frequent consistent DB snapshots and restore drills. An offline monthly export by itself is insufficient.

### Newer database snapshot with older media

If only publication settings, stories or other database records have changed, an independently protected database snapshot can preserve withdrawals without transferring the entire photo collection again. Keep the existing full backup procedure. Take a fresh full backup whenever new or changed image files would be needed. A database snapshot cannot replace missing photos.

Use `DATABASE=/path/to/album.sqlite3 python ops/snapshot.py /protected/newer.sqlite3` on the trusted source. This file contains private family data. Protect it like the complete package, including encryption, independent access control and expiry. Record its SHA-256, source and capture time in the independent inventory when created. On a private recovery machine verify both artifacts belong to the same project, that the snapshot is newer than the media package and that it is the latest available. Set `SNAPSHOT_SHA256` from the trusted inventory. A digest calculated from the received file alone cannot establish provenance or freshness.

Choose one command. Both accept a standalone database from the current schema on a protected offline volume. The encrypted archive command expects the separate snapshot to have already been decrypted and authenticated there.

```sh
python ops/portable.py restore /protected/package /protected/recovery --snapshot /protected/newer.sqlite3 "$SNAPSHOT_SHA256"
python ops/offsite.py recover /vault/recovery.key /backups/unique.tar.age /protected/recovery --snapshot /protected/newer.sqlite3 "$SNAPSHOT_SHA256"
```

Only the selected snapshot supplies database rows and permissions. The older package supplies verified files for its matching claimed photo keys and upload digests. The command aborts on a mismatched digest, missing or divergent confirmation history, unverified legacy image or unavailable photo. Obtain a matching complete backup if these checks fail. Do not bypass a failed recovery by serving the older package. The confirmation check cannot detect every stale snapshot. Some changes, including making a story private, have no separate receipt. Reconcile changes since the snapshot and test anonymous and owner access before opening traffic.

### Reducing repeated object reads

When a trusted, complete earlier export of **the same installation** is local to the backup operator, keep it read-only. With the same write freeze and isolation as a full export, run:

```sh
python ops/portable.py export /protected/next-package --reuse /protected/new-package
python ops/portable.py verify /protected/next-package
python ops/portable.py restore /protected/next-package /protected/next-recovery
```

Each export snapshots the database again. It copies only currently claimed image parts. A reusable part must have the same immutable object path and recorded base digest. The tool verifies the earlier package, checks copied bytes against the verified part digest and verifies the resulting package. New objects and older rows without a recorded base digest come from the configured store. A damaged previous package stops reuse. Investigate the damage and use a full export to a fresh destination if the live source is intact. Never pass a working recovery directory as the previous package.

The result is a standalone full copy, with no hard links or chain to retain. This reduces object requests and download traffic when prior media are already local. It still needs space for a full package, a full local read of the previous package and an in-memory index per file. It does not detect damage in skipped live objects. Include periodic full reads of the live store in the drill. Enforce retention separately on every old copy. Always check changes made **after** the snapshot before reopening.

`python manage.py test kitchen.browser.DirectStorage` uses a local simulated bucket. In the two-cover case, the initial export read four image parts, adding another cover read four more, and withdrawing its public photo permission required no further object reads. The retained photo was available only to the owner after disk restore. Actual provider costs and off-site transfers are outside this test.

The local `python ops/smoke.py` rehearsal creates synthetic public and private records, tests corruption, links and destination reuse, then starts Gunicorn on a temporary Unix socket from the restored copy. It checks public recipe and export access, original and thumbnail privacy, access by the family manager, and that the backup still verifies afterward. It also restores a subsequent export after deleting a story and a photo and withdrawing another image. It does not exercise a remote bucket, off-site encryption or changes after the last snapshot.

### Encrypted off-host copy

Optional operator tool. The application has no new runtime dependency. Use a trusted installation of [age and age-keygen](https://github.com/FiloSottile/age) on the collector and recovery workstation. The rehearsal used 1.4.0. Generate the key pair on a separate recovery workstation, under a restricted account on an encrypted volume. Keep the private identity offline, independently recoverable and outside the application, collector and repository. Give the collector only the verified public recipients file. Use a dedicated backup key for this project.

```sh
umask 077
age-keygen -o /vault/recovery.key
age-keygen -y -o /vault/recipients /vault/recovery.key
```

Use the portable export procedure first. Keep the completed source read-only. The example uses a preconfigured SSH alias with a verified host key and a dedicated read-only account. Use a fixed operator command. Never accept a command or destination from a web request. The remote process must send only the package to stdout. The collector sees plaintext in memory before age encryption, so it must be trusted. Backup data crosses the network over SSH. Approve the storage location, transfer, retention and access policy before using real family data.

```sh
python ops/offsite.py seal /protected/recipients /backups/unique.tar.age \
  ssh -T -o BatchMode=yes -o StrictHostKeyChecking=yes backup-source \
  /opt/mama/python /opt/mama/ops/offsite.py stream /protected/new-package
```

The collector requires a new path on a private filesystem supporting hard links. It publishes the encrypted file only after receiving the expected stream header and both processes exiting successfully. Keep a protected independent inventory with the expected snapshot time, source and encrypted file digest. Encryption for a public recipient alone cannot identify the sender or guarantee that a backup is current. Verify the inventory before recovery. The source still holds a plaintext package and the collector needs room for one full encrypted copy per retained snapshot. Reusing source media does not reduce the size of this transfer.

On an isolated recovery machine use a new destination on a protected, quota-limited mount with room for both the temporary unpacked package and the restored working tree. The tool waits for decryption to finish and checks the portable manifest before returning a usable tree. Clean up incomplete temporary trees after a crash. Follow the withdrawal checks and private startup procedure above before serving any requests.

```sh
python ops/offsite.py recover /vault/recovery.key /backups/unique.tar.age /protected/new-recovery
```

Run `python ops/smoke.py --offsite` for a synthetic round trip with disposable keys. It checks empty input, interrupted transfer, incorrect identity, a truncated encrypted file, existing destinations and the recovered photo permissions. It does not provision a backup schedule, key custody or retention policy.


## Family mail

Requests start at a public recipe. A requesting family can invite up to five different families per rolling day. Only a preset reason is delivered. One record covers both directions across all versions. Pending requests close upon withdrawal of the source book. Already accepted correspondence stays independent of recipe publication. Either side can end it permanently. Past letters remain visible to the participants. There is no public message feed or email notification.

The database and backups contain private letters in plaintext. Restrict operational access accordingly. In the admin interface, Letter reports show only the reported body and sending family. Match the sender to the correct account before acting, especially if family display names repeat. Neither full inboxes nor unrelated letters are registered in admin. Review the retention and contact policy before opening the service.


## Upgrading family albums

Back up the database before applying migration 0006. Stop old workers during migration. This data split has no automatic reverse migration. Legacy story text moves into private memories and the corresponding translation row leaves the recipe. When the previous translation rows cannot be unambiguously mapped they are omitted. Existing covers start private and require a separate approval for their new independent link. A household can review them in the album. Backups contain private photos, stories and correspondence.

## Home page draws

Migration 0007 starts the aggregate front placement counter at zero for all dishes. It records server placement on a fresh home GET, not actual reading, clicks or a visitor identifier. Only a random token and a list of dish IDs are needed for pagination. The order lives in the single worker’s separate bounded local cache for up to 30 minutes. A restart, expiry or eviction causes a fresh draw. Visibility is always rechecked. If moving to multiple workers, share this cache to keep pagination consistent.

After migration 0019 run `python manage.py rebuild_search` to refresh [place aliases](provenance.md). Existing letters default to no consent for public geographic totals.

When upgrading to the CLDR 49 province labels, run `python manage.py rebuild_search` before reopening search, even on databases that already passed migration 0019. The previous locale data could associate Shaanxi with Shanxi and Xinjiang with Xizang. Rebuild again if rolling back to a different label set. Check the aliases with `python manage.py test kitchen.test_places kitchen.test_search kitchen.browser.MobileProvenance`.

### Private album deletion

Deleting a private memory removes the active entry and any translations, detaches its cover references across the book, and leaves a confirmation with the object ID. An unreferenced photo becomes `retired` immediately. New portable packages exclude its image files. The metadata and quota charge remain on the source until cleanup. Prior backups, existing downloads, short-lived signed URLs and cached responses can outlive the change.

Use the existing `clean_photos` inventory and review retention holds before applying cleanup with writers stopped. Eligibility depends on upload age (over 24 hours), not time since removal. The command handles unreferenced stored images including their derivatives. Staging uploads in an object bucket need a separate expiry rule for `incoming/`. Verify noncurrent object versions and backup retention independently. A database delete alone cannot guarantee physical erasure across storage and backups.
