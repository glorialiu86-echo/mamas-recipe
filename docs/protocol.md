# mama/1

A UTF-8 JSON document represents one family’s original-language revision.
The protocol text and generated schema are offered under [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/).
This does not apply to the family’s content.

- `format` is exactly `mama/1`. Use [the full schema](schema.json) or a running site's `/schema.json`.
- `recipe` contains `title`, `cook` (preferred credit), `pride` (written only by the recorder, required for publication, blank allowed for a private draft), `story` (empty compatibility slot on export), `language` (language tag), `country` (two-letter code), `region` (first-level division), `no_region` (true only if inapplicable), and optional city text in `city`. These are origins, never coordinates or a cook's address.
- Optional `recipe.festivals` holds up to eight confirmed festival names of up to 50 characters each. Optional `recipe.relation` is the cook’s relationship to the recorder, up to 50 characters. For example, a daughter interviewing her mother records “mother” here. The tribute page uses the opposite perspective. Leave unknown tags out. Both tags are public with the recipe.
- `ingredients` are ordered objects with name, amount and unit strings. Preserve the exact words and ranges. An empty string means unknown. In the web editor, each line uses up to three columns separated by vertical bars. The columns cannot contain vertical bars or newlines.
- `steps` are ordered action strings. Preserve conditions, cues, yield_text, substitutes, storage and unknown (pending questions) separately. Do not invent precise values. Keep unmeasured words verbatim. The editor accepts up to 5,000 characters across ingredient lines and 10,000 across steps.
- Export also includes version (one-based, including unpublished revisions), license, source (family, cook, version, URL), credits for previous families, translations and responses. Photos stay outside the document. The source version retains authority. Translations are supplementary and local browser translations are ephemeral.
- Responses belong to one version. The kinds are success, attempt, issue and safety. Only the first counts toward family honors. Voluntarily supplied locations belong to that attempt. No home addresses or inferred locations.
- [External interviews](../static/SKILL.md) use a [partial input](interview.schema.json). The importer loads recipe evidence only. It ignores any pride supplied by a tool. Source credits for in-site adaptations are attached via Fork or proposal review. Use Fork for an existing public recipe. Import never authorizes publishing or restores an identity, license, photos or other people's letters.
- Exporting a private draft does not license it. Public recipe text uses Family Share / 1 below. A withdrawn work may have previously been shared.

## Adaptations and proposals

**Make my version** opens an interview with the published method as reference. Confirm what your family kept and changed. Use the separate export prompt in that chat and import on the same adaptation page. The source link, cook and version are credited by the site even if the assistant omits them. The prompt excludes the original credit, location, pride, memories, letters and images. Manual editing is optional.

A published adaptation can offer a specific version back to the original family. Publishing another revision does not change that offer. A new explicit offer replaces the pending one and invalidates its old preview. The recipient can compare methods before saving a private revision, with their own cook and origin, the offered text and language, and a blank pride field. Publication requires separate confirmation. Withdrawal or removal of the offered version cancels the offer.

Migration 0014 pins older pending offers to the most recent approved version visible to the previous review screen. The former flag did not record which version the sender originally selected.

## Optional memories

The [interview document](interview.schema.json) accepts an optional `recipe.memories` array. Each entry contains only `kind` and `text`. Choose `first` for a first taste, `why` for a lasting impression, `story` for an anecdote and `interview` for reflections. The maximum is 20 entries of 4,000 characters each. Older `recipe.story` text is treated as one private memory. Do not place memories in steps, cues, unknowns or other recipe fields. Ask before sending any material to an external service. Only polish supplied recollections with confirmation. Never invent a person, event or feeling.

Each item belongs to the dish across versions. Saving a new document adds private memories without replacing earlier ones. Importing from the album saves only memories. Neither route accepts visibility flags inside a memory. The recorder writes every pride line independently. The site discards any imported pride and does not prefill it from earlier versions. A faithful translation is separate from the original.

A manager can publish an individual item after preview. Editing a story makes it private again. No recipe publication, withdrawal or fork changes item permissions. An item marked public has a standalone link even when the recipe is private. Hiding the entire dish for moderation also suppresses those links. Neither private nor public memories join recipe exports, translation bundles, forks or merges. Share cards omit memories by default. For a [cook’s keepsake](tribute.md) the manager can explicitly choose one already public portrait, preview it and confirm consent. Making that photo private removes it from the live keepsake. Public memories remain outside the recipe license. Existing saved copies cannot be revoked.

## Family Share / 1

Only publish with the consent of the cook and rights holders. Public recipe text may be copied, translated, adapted and shared noncommercially. Credit the family, cook, source URL and original version. Identify changes and keep these same terms. Photos and public letters are authorized for display on this instance, with public letter text included in exports. Private correspondence is excluded. Get separate permission for other uses. Private drafts grant no sharing rights. Withdrawing the original cannot retrieve copies, forks or credits already shared.

## Translation sidecars

Each translation is a language code and a lines array bound to the exact version. Take nonempty title, pride, cues, conditions, substitutes, storage and unknown in order, then each ingredient name, then each step. Deduplicate exact strings in first-occurrence order. A translation has one string per resulting line and must preserve the ordered numeric tokens within each line. Never translate the separate amount, unit or yield fields. Translating an existing pride line does not authorize generating one.

On the version page, the family manager can prepare a prompt for an external translator or connect their own provider. The review form accepts an object mapping primary language codes to translated line arrays. Review every line with the family. Paste a whole chat reply, including an optional code fence. Saving updates only languages present in the reply on this revision, up to 12 in total. Each language can be withdrawn separately. Duplicate language keys and multiple documents are rejected. A new revision starts without any inherited translations. Visitors receive the matching translation when available. The original stays visible and can be copied without translations.

### Reading across languages

On the public shelf, family album and recipe, matching family translations take priority. Where available, an installed browser language pair can translate public text automatically. The shelf and album translate titles and quotes. The recipe adds ingredient names, actions, cues, conditions, alternatives, storage and open questions. The original is printed alongside each translation. The original-language switch hides the translations. The on-device label sits beside the family credit and is never inserted into the quote. The keepsake for elders always uses the recorder's original quote.

A reader can also open **Translate with your own AI** on a public recipe in a different language, inspect the text, copy it into a new chat and paste the complete reply back. The browser generates a random reference for this page load and checks it, line count and measurement tokens before displaying anything. A response for another tab or revision must be regenerated. The reply is rendered as plain text and only changes this tab. It does not update the family translation, export, public share card or server. Reloading clears it. No keys or sign-in are required. External conversations and clipboard contents remain subject to the reader's device and provider policies.

This request includes only the public fields listed above in reading order, including repeated lines. No separate quantities, units, yield fields, credits, location metadata, photos, memories or letters are included. Public free text may itself mention names or places. Inspect it before copying. Numeric checks include common signs, fractions, temperature scales, percentages and abbreviated units. They cannot detect every unit written in words, altered meanings, omitted actions or inaccurate translations. Check the original with the family if uncertain.

Each visible public cooking letter has a separate reader on the recipe and recreation pages. Its translation request contains only the result and optional changes. It excludes other letters, attribution, location fields, photos, recipes and private messages. The visitor must copy it manually to involve another service. The temporary translation and original switch affect that letter alone.

Automatic letter translation requires both an installed language detector and a translator. We skip automatic detection for fewer than 12 characters and skip translation when detector confidence falls below 0.85. These are conservative product choices. We never infer a letter’s language from the recipe or country. Availability checks time out after 3.5 seconds. The original stays readable throughout. See the browser documentation for [language detection](https://developer.chrome.com/docs/ai/language-detection) and [translation](https://developer.chrome.com/docs/ai/translator-api).

Run `python manage.py test kitchen.browser.MobileReading kitchen.browser.TwoKitchens kitchen.tests.Journey.test_translation_measurements` in local development. Browser tests use synthetic translations and a simulated device translator. They verify presentation and isolation, not the linguistic quality or availability of an actual device language pack.
