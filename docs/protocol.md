# mama/1

A UTF-8 JSON document represents one family’s original-language revision.
The protocol text and generated schema are offered under [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/).
This does not apply to the family’s content.

- `format` is exactly `mama/1`. Use [the full schema](schema.json) or a running site's `/schema.json`.
- `recipe` contains `title`, `cook` (preferred credit), `pride` (written only by the recorder, required for publication, blank allowed for a private draft), `story` (empty compatibility slot on export), `language` (language tag), `country` (two-letter code), `region` (first-level division), `no_region` (true only if inapplicable), and optional city text in `city`. These are origins, never coordinates or a cook's address.
- `ingredients` are ordered objects with name, amount and unit strings. Preserve the exact words and ranges. An empty string means unknown. In the web editor, each line uses up to three columns separated by vertical bars. The columns cannot contain vertical bars or newlines.
- `steps` are ordered action strings. Preserve conditions, cues, yield_text, substitutes, storage and unknown (pending questions) separately. Do not invent precise values. Keep unmeasured words verbatim. The editor accepts up to 5,000 characters across ingredient lines and 10,000 across steps.
- Export also includes version (one-based, including unpublished revisions), license, source (family, cook, version, URL), credits for previous families, translations and responses. Photos stay outside the document. The source version retains authority. Translations are supplementary and local browser translations are ephemeral.
- Responses belong to one version. The kinds are success, attempt, issue and safety. Only the first counts toward family honors. Voluntarily supplied locations belong to that attempt. No home addresses or inferred locations.
- [External interviews](../static/SKILL.md) use a [partial input](interview.schema.json). The importer loads recipe evidence only. It ignores any pride supplied by a tool. Source credits for in-site adaptations are attached via Fork or proposal review. Use Fork for an existing public recipe. Import never authorizes publishing or restores an identity, license, photos or other people's letters.
- Exporting a private draft does not license it. Public recipe text uses Family Share / 1 below. A withdrawn work may have previously been shared.

## Optional memories

The [interview document](interview.schema.json) accepts an optional `recipe.memories` array. Each entry contains only `kind` and `text`. Choose `first` for a first taste, `why` for a lasting impression, `story` for an anecdote and `interview` for reflections. The maximum is 20 entries of 4,000 characters each. Older `recipe.story` text is treated as one private memory. Do not place memories in steps, cues, unknowns or other recipe fields. Ask before sending any material to an external service. Only polish supplied recollections with confirmation. Never invent a person, event or feeling.

Each item belongs to the dish across versions. Saving a new document adds private memories without replacing earlier ones. Importing from the album saves only memories. Neither route accepts visibility flags inside a memory. The recorder writes every pride line independently. The site discards any imported pride and does not prefill it from earlier versions. A faithful translation is separate from the original.

A manager can publish an individual item after preview. Editing a story makes it private again. No recipe publication, withdrawal or fork changes item permissions. An item marked public has a standalone link even when the recipe is private. Hiding the entire dish for moderation also suppresses those links. Neither private nor public memories join recipe exports, translation bundles, forks or merges. Share cards omit memories by default. For a [cook’s keepsake](tribute.md) the manager can explicitly choose one already public portrait, preview it and confirm consent. Making that photo private removes it from the live keepsake. Public memories remain outside the recipe license. Existing saved copies cannot be revoked.

## Family Share / 1

Only publish with the consent of the cook and rights holders. Public recipe text may be copied, translated, adapted and shared noncommercially. Credit the family, cook, source URL and original version. Identify changes and keep these same terms. Photos and public letters are authorized for display on this instance, with public letter text included in exports. Private correspondence is excluded. Get separate permission for other uses. Private drafts grant no sharing rights. Withdrawing the original cannot retrieve copies, forks or credits already shared.

## Translation sidecars

Each translation is a language code and a lines array bound to the exact version. Take nonempty title, pride, cues, conditions, substitutes, storage and unknown in order, then each ingredient name, then each step. Deduplicate exact strings in first-occurrence order. A translation has one string per resulting line and must preserve the ordered numeric tokens within each line. Never translate the separate amount, unit or yield fields. Translating an existing pride line does not authorize generating one.

On the version page, the family manager can prepare a prompt for an external translator or connect their own provider. The review form accepts an object mapping primary language codes to translated line arrays. Review every line with the family. Saving replaces only that revision's translations. A new revision starts without any inherited translations. Visitors receive the matching translation when available. The original stays visible and can be copied without translations.
