# Public cover translation

Home, search and family shelves use the visitor's selected language. Family-reviewed translations take priority. For a missing translation, an approaching card requests work by public revision ID. The page displays the original immediately. The browser checks for results in groups for up to 45 seconds. A later visit can use the result even if the tab closed. Changing to original text also hides the machine label. A dropped connection, timeout or 5xx response can trigger two more cache lookups within the same time window. The client stops on a rate limit or a permanent refusal. The original stays readable throughout.

If the family approves a translation while a card is waiting, the next lookup uses that version’s own reviewed title and quote. Identical machine inputs can share a translation job, but family wording is always tied to its public revision. A missing custom relationship can still arrive separately. The shelf displays a ready caption or relationship immediately while polling for the rest. A saved family translation that fails measurement validation cannot suppress the normal short-caption fallback. The original method stays out of the request. Changing the site language in another tab stops the old shelf from requesting work in the new language. Already settled cards update on the next page load.

The server rebuilds the input from the latest approved public page. There is no arbitrary text endpoint. A job combines title, pride and any recorder-approved highlights. The poster reads only existing translations. Standard relationship labels use a static nine-language table. When the recorder adds a custom relationship, a missing translation can join the same request. The cache uses the exact label, source language and target language, so the same label can be reused across dishes. When a family translation or a cached caption already exists, only the missing custom label is sent. Family names remain in the original script. It includes original language, the family's country code and first-level region, and up to eight short ingredient names for context. These fields help distinguish a local dish from a similar dish in the target culture. Highlights may contain a complete selected step or measurement. Other method data, family credit, city, photos, memories and correspondence are excluded. All free text could itself contain personal data. Review it with the family before publication.

The SHA-256 cache key covers the input, target language and format revision. A change to instructions alone does not trigger a mass retranslation. Identical inputs across recipe versions share a result. The worker checks publication and input identity before and after the HTTPS call. A new public revision of the same recipe can receive an in-flight result when the caption input is unchanged. A changed custom relationship is checked separately. An old nickname cannot be applied to a new label. The cache is served only via matching public versions. It is separate from approved translations and may retain unused translated strings after withdrawal. Treat databases and backups as private.

Place labels come from the [controlled catalogue](provenance.md). Neither browser translation nor a model determines administrative names or classification. Reading a recipe or memory never starts a cover job.

## Run

Apply migrations first. Use the same dedicated SQLite database for both processes. Set `MAMA_COVER_QUEUE=1` in the web process when enabling this feature. Only the worker gets access to the credential file. Supply the absolute path of a private, mode 0600 Beijing Model Studio credential CSV in `MAMA_TRANSLATOR_CSV` on the worker. Keep credentials outside static, media, release packages and backups of the code. Use separate process permissions for production. The worker accepts only the Beijing workspace host and never follows redirects.

Set `MAMA_COVER_DAILY_FEN` to the agreed rolling 24-hour limit in fen (default 0, disabled) and `MAMA_COVER_RPM` to the maximum calls per minute (default 12). Start one worker with `python manage.py translate_covers`. Use `--once` to process at most one job. Use `--stats` for aggregate calls, status, token counts and estimated micro-yuan by target and model. No credential is needed for statistics. The worker reserves cost before contacting the provider, releases the unused portion on measured usage, and retains the full reservation if usage is unknown. A failure delays retry for six hours. The two-minute lease allows recovery after a crash. A crash after a provider received a request can cause a second charge on recovery. The local ledger is an application limit, not a cloud billing lock. Recheck prices before enabling and after any price change.

## Verification

The Beijing [Qwen-Flash list price](https://help.aliyun.com/zh/model-studio/qwen-flash) used here is CNY 0.15 per million input tokens and 1.50 per million output tokens for short prompts. Four synthetic mobile card translations across Chinese, Spanish and English used 1,172 input and 158 output tokens. That is CNY 0.0004128 for the four calls at list price, roughly CNY 1.03 per 10,000 similarly sized cold translations. This is a small sample, not an invoice. A cached read has no inference charge.

A paired test kept the Chinese title, quote and Spanish target fixed and varied country, region and ingredients. The Shandong version yielded “jiaozi” and the Galician version yielded “empanadas de atún”. An explicit China-specific terminology hint was used after a prior mistranslation. This is a regression example, not a general accuracy result. Generated captions can lose nuance or misidentify a regional dish. Keep the original accessible.

Run `python manage.py test kitchen.test_covers kitchen.browser.MobileReading kitchen.browser.TwoKitchens` in local development. These tests do not contact a provider.

### Cold visits and concurrent readers

The endpoint accepts up to 18 public page IDs. It fetches existing cache entries together, then inserts missing jobs in a single batch with unique content keys. Concurrent requests leave reservations and completed translations intact. A pending caption normally carries the custom relationship, so a poll does not also queue that label separately.

The SQLite regression fixture uses 18 distinct captions, including 17 sharing a custom label. Across a cold request, a pending read and a warm read, Django recorded 3, 2 and 2 SQL statements respectively, down from 91, 19 and 36. These are query counts for that fixture, not production latency or billing measurements. A separate test sends eight concurrent requests for one missing caption, runs a mocked worker once, then verifies all eight readers get the same cached result. Mobile browser tests interrupt the first homepage request and check both the homepage and family album without reloading. No API credentials are needed.

## Reading beyond the cover

Use the explicitly selected interface language first, then the first supported browser preference. For example, a browser requesting Dutch followed by Spanish will see the Spanish interface and Spanish cards. If all preferences are unsupported, keep the first requested language for personal prompts and available family translations. It cannot enqueue a new provider language.

A family can add reviewed translations to a **public text memory** from its own link. The existing copy, paste or file, preview and confirmation workflow uses just that memory as one passage. No recipe fields, photos, other stories or account details accompany it. English is included. A reader opens the original first and can switch with an ordinary link. The visitor copy action always uses the original. Neither workflow sends memories to the cover worker.

Hiding a memory hides all its translations. The family sees saved translations when previewing republication. Changing the source text clears those translations. Each submission checks the current memory revision, and translations stay outside recipe documents. Run migrations through 0023 before starting the updated app.

### Taking a public recipe to a personal AI

The public HTML includes a selectable teaching prompt and a separate translation prompt even if browser scripts fail. Copy buttons appear once interactive. A denied clipboard request selects the text for manual copying. The family translation link also works without scripts.

The translation prompt uses the original public recipe and the visitor's language even while reading another family-reviewed translation. It includes the quote, region context, method and household measurements. Attribution fields, photos and stories stay outside this prompt. Free text may still contain names. Review before sharing. No provider receives this prompt from the site.
