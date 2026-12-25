# mama/1

A UTF-8 JSON document represents one family’s original-language revision.
The protocol text and generated schema are offered under [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/).
This does not apply to the family’s content.

Choose the schema by direction. Each public endpoint serves JSON Schema 2020-12 without an account. The two `mama/1` documents have different responsibilities.

| Purpose | Schema on a running site | Offline file | Example |
| --- | --- | --- | --- |
| Import an interview, including unfinished drafts | `/interview.schema.json` | [Interview](interview.schema.json) | [ChatGPT draft](../kitchen/fixtures/chatgpt-split-draft.txt) |
| Import a reader’s actual attempt | `/recreation.schema.json` | [Cooking notes](recreation.schema.json) | [Gemini notes](../kitchen/fixtures/gemini-coach-zh.txt) |
| Read a version exported by the site | `/schema.json` | [Full recipe](schema.json) | `/r/{book}/v/{version}/export/` |

Fixtures are fictional. The cooking example names a specific test book and version. Use the original teaching or cooking notes prompt for a real attempt. Never change identifiers to attach another cook’s notes to a different revision.

Schema validation checks shape only. The site also checks evidence, field combinations, regional codes, limits, version references and permissions. Importing a draft cannot approve publication, choose a successful outcome or confirm a substitution.

## Recipe exports

- `format` is exactly `mama/1` for a recipe.
- `recipe` contains `title`, `cook` (preferred credit), `pride` (written only by the recorder, required for publication, blank allowed for a private draft), `story` (empty compatibility slot on export), `language` (language tag), `country` (two-letter code), `region` (first-level division), `no_region` (true only if inapplicable), and optional city text in `city`. These are origins, never coordinates or a cook's address.
- Optional `recipe.festivals` holds up to eight confirmed festival or topic names (without the display #) of up to 50 characters each. Optional `recipe.relation` is the cook’s relationship to the recorder, up to 50 characters. For example, a daughter interviewing her mother records “mother” here. The tribute page uses the opposite perspective. The relationship can be familial or chosen, such as a neighbor, a friend or someone who raised the recorder. Keep custom wording. Leave unknown tags out. Both tags are public with the recipe.
- `ingredients` are ordered objects with name, amount and unit strings. Preserve the exact words and ranges. An empty string means unknown. Optional `original` keeps a household description verbatim. With words alone leave amount and unit empty and omit basis. With a quantitative reference keep the words and supply both amount and unit with `basis` set to `measured` (actual measurement) or `estimated` (explicitly accepted, grounded AI approximation). The latter must always be marked approximate and excluded from numeric diffs. Ordinary three-field entries remain valid. Editor serialization uses name | amount | unit | original | basis, without embedded bars or newlines. Demonstration photos belong in the recipe album with independent visibility, never in the document.
- `steps` are ordered action strings. Use conditions for actual tools (including everyday objects) and cooking conditions. Keep actions involving these tools in steps. Record packaged products by their confirmed names and variable amounts as stated. Publication needs at least one ingredient, action, cue or condition, with no minimum for any individual list. Preserve conditions, cues, yield_text, substitutes, storage and unknown (pending questions) separately. Do not invent precise values. Keep unmeasured words verbatim. The editor accepts up to 5,000 characters across ingredient lines and 10,000 across steps.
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

Each translation is a language code and a lines array bound to the exact version. Take nonempty title, pride, cues, conditions, substitutes, storage and unknown in order, then each ingredient name, then each step, then highlights, then nonempty ingredient original descriptions. Deduplicate exact strings in first-occurrence order. A translation has one string per resulting line and must preserve the ordered numeric tokens within each line. Never translate the separate amount, unit or yield fields. Translating an existing pride line does not authorize generating one.

On the version page, the family manager can prepare a prompt for their own AI chat. The review form accepts an object mapping primary language codes to translated line arrays. Review every line with the family. Paste a whole chat reply or select its text file. Include English unless the original is English. Saving updates only languages present in the reply on this revision, up to 12 in total. Each language can be withdrawn separately. Duplicate language keys and multiple documents are rejected. A new revision starts without any inherited translations. Visitors can select a saved translation. The original stays visible and can be copied without translations.

### Reading across languages

Public cards prioritize family translations. The [card worker](cover-translation.md) can translate the title, quote, approved highlights and custom relationship labels. Search can reuse cached public titles and relationship labels. Quotes and highlights stay out of the search index. Machine translations never overwrite the original or enter the recipe export. The original-language switch hides translated card text.

**Copy original** copies the current revision’s original recipe object, including the recorder’s own words and household measures. It excludes translations, separate memories and public letters. For the complete export with attribution and version, use the JSON download. When the clipboard is unavailable or unresponsive, the browser selects the text for manual copying if the reader is still waiting.

Recipes open in the original language unless a reader explicitly selects a saved language. The prominent copy button prepares a readable translation request with the public recipe, including measurements and yield. Family country and region are hints about the dish's context. Do not infer its invention or substitute a similar target-language dish. Each public story has a separate copy action on its own page. Photos, memories and letters are never bundled with a recipe request.

When a family manager adds a recipe or story translation, the editor accepts a pasted reply or a UTF-8 file up to 500 KB. If a different reply is already present, choose which one to review. Switching retains edits to each choice in the open page and clears the previous confirmation. Only the selected text is submitted. A new paste while the file is loading takes precedence. Reloading or leaving the editor can discard unsaved changes.

For optional side-by-side reading, a separate prompt references the displayed lines, leaving quantities and yield in place. The browser checks a per-load reference, line count and numeric tokens. The same numeric checks apply to family translations and card text. They include signs and common unit abbreviations after fractions such as ½ kg or 1½ tsp, allowing ordinary and nonbreaking spaces. They cannot detect mistranslations or every unit change. A saved translation that fails these checks remains in the manager’s editor and is omitted from public reading and recipe exports. Invalid cached captions fall back to the source without triggering automatic retries. Replies are plain text in the current tab, cleared on reload. Visitors cannot save translations. Clipboard and external chats are controlled by the visitor.

Each visible public cooking letter has a separate reader on the recipe and recreation pages. Its translation request contains only the result and optional changes. It excludes other letters, attribution, location fields, photos, recipes and private messages. The visitor must copy it manually to involve another service. The temporary translation and original switch affect that letter alone.

Automatic letter translation requires both an installed language detector and a translator. We skip automatic detection for fewer than 12 characters and skip translation when detector confidence falls below 0.85. These are conservative product choices. We never infer a letter’s language from the recipe or country. Availability checks time out after 3.5 seconds. The original stays readable throughout. See the browser documentation for [language detection](https://developer.chrome.com/docs/ai/language-detection) and [translation](https://developer.chrome.com/docs/ai/translator-api).

Run `python manage.py test kitchen.browser.MobileReading kitchen.browser.TwoKitchens kitchen.tests.Journey.test_translation_measurements` in local development. Browser tests use synthetic translations and a simulated device translator. They verify presentation and isolation, not the linguistic quality or availability of an actual device language pack.

## Optional highlights

`recipe.highlights` holds one to three distinct short lines, at most 80 characters each. Extract a complete step, a line of cues, conditions or yield_text, or one ingredient joining nonempty name, amount and unit with single spaces. Keep qualifications and original quantities. Omit the field without evidence. Neither personal memories nor the pride statement are sources. Skip ingredient highlights for rows with original wording or estimates to avoid losing qualifiers. The signed import preview starts unchecked. Only selected lines survive the save. Matching a line verifies its source in the document. The recorder must still verify it with the cook. Both sharing views use that same saved selection and read the existing cover translation cache.

Family provenance uses the [controlled catalogue](provenance.md). Supply a listed country code and a matching subdivision name or code. Leave unconfirmed fields blank in drafts. Supporter permissions are separate from recipe documents.

## Optional recreation records

A cook can attach a photo and a short public letter to one published revision. The cook can also copy an independent prompt from that revision, then paste a reply or upload UTF-8 text up to 500 KB. Only the original cooking instructions and revision identifiers go into the prompt. The site does not contact an AI service.

The import envelope contains `format` equal to `mama/recreation/1`, integer `recipe` (book ID), integer `version` and a nonblank `result` (up to 3000 characters). Optional strings are `source`, `substitutions`, `effect` and `problems` (1000 each), `changes` (method, 2000) and `actual_yield` (80, including unit). Optional `items` contains up to 30 partial edits. See [response fields](schema.json).

- `action` is `amount`, `swap`, `remove` or `add`. Use the one-based ingredient position `ref` in the original revision once at most. Additions omit it.
- Keep actual `name`, `amount` and `unit` separate (strings, 120 each). For an amount change provide the amount. Additions and replacements require the actual name. For removals omit all three. A row may include a `reason` of up to 400 characters.
- A recipe ID or revision mismatch cannot be fixed by renumbering. When the same recipe has another publicly readable revision, the reader can resubmit the reply there for a fresh preview. Permission and ingredient references are checked again. A format correction request contains the protocol and validation hint without the currently open recipe’s identifiers or ingredients.
- A preview never publishes. The cook picks the outcome, checks any swaps or removals individually and decides whether to supply a location. Approval, identity, calculated differences, photos and location are never imported from the assistant. Unmentioned ingredients carry no claim.
- Only a cook can confirm equivalent portion sizes. For compatible positive amounts and yields, per-portion change is 100 × ((actual amount / original amount) / (actual yield / original yield) − 1). The server uses exact ratios for direction, then rounds for display. Supported examples include mass in mg/g/kg, volume in ml/l and matching count units. Common written metric units and diner counts in the nine interface languages can be compared across languages. For example, 100 克 for 2 人 and ¼ kilogramo for 4 personas means 25% more per person. Diner counts and counts of servings remain separate. Recognized values include ordinary fractions, ½, 1½, 1 1/2 and full-width digits. Only comparison uses this normalization. Original text stays unchanged in the recipe, record and export. A tiny positive remainder can show a decrease of >99.9%. Only an explicit confirmed removal produces the minus symbol. Unknown units, approximate ranges, ambiguous cup sizes or missing confirmation leave the values as written. No density or conversion between mass and volume is assumed.

Public exports retain authorship and optional fields under `responses[].practice`, alongside the existing response text and public locality. The original `recipe` is unchanged. The separate consent for geographic aggregation is never exported. Filtering, reports, withdrawal and visibility follow the associated letter and its recipe revision.
