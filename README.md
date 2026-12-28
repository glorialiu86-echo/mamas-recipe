# Mama’s Recipe

**Come for the recipes. Stay for the love.**

**春节回家，采访一下妈妈。**「妈，我没玩手机，我在采访您！」举起手机当话筒，让家里大厨挑一道最想向世界炫耀的菜。不会做饭也能当个好记者。

[春节首发文案与短片脚本](docs/spring-festival.md) · 本地启动后打开 /spring/ 查看随机家常菜邀请语、制作邀请卡。家庭相册和已公开的菜谱也可以在浏览器里生成 PNG 分享卡，菜谱卡优先使用已选择公开的照片。HTTPS 公网页面会在本地生成二维码。

An independent, noncommercial, self-hostable family cookbook. [家庭档案与停运归还](docs/family-archive.md) · [图片与成本](docs/storage.md) · [部署地区与隐私](docs/regions.md) · [迁移与恢复](docs/operations.md). Each household keeps an album. Each dish credits the person who makes it. The recorder writes one line about what makes them proud. Keep the cook’s words, even when measurements are unknown.

A returning recorder can review the previous facts before copying them with the interview instructions into a new conversation. The follow-up excludes the pride statement, memories, photos, correspondence and translations. Check names, locations and free text before pasting into another service. The update preview shows changed and omitted fields. A corrected import always creates a new draft and never overwrites the earlier page.

## A keepsake for the cook

[大厨的分享页与长图](docs/tribute.md) · A recorder can share a cook’s own view of the original words of pride, an explicitly chosen public photo and feedback from other kitchens. No login is needed to open the page or save the image.

## Community care

[社区治理、权限与费用](docs/community.md) · Family feedback, revisions and independent recreations help refine a recipe. Review handles safety and rights concerns. Volunteer access is language-scoped and expires. No paid moderation service is enabled.

## Finding a family dish

The home page shuffles a sample of up to 198 confirmed public recipes without replacement per draw. Stars and past popularity have no influence. Useful notes, open questions, public photos and stories are alternative ways to add context. Repetition gives no extra credit. The first few spots include chances for new and less frequently shown dishes. The counter belongs to the dish across revisions, never to a visitor. Family albums keep their own ordering.

## Family memories

选图时浏览器可以生成[漫画封面](docs/design.md)。保留餐桌和菜肴，蒙版仅处理上沿。选原照或处理失败时照常保存。

每份菜谱都能单独存放回忆和多张照片。可以只讲一件小事，或继续用自己的 AI 整理口述。点「保存私藏」会私藏菜谱和新增记忆。点「公开发布」会一起公开，取消家庭记忆旁的「公开」可只发布菜谱。只有菜谱公开时，才能公开其中的故事和照片。撤回菜谱时，所有家庭记忆一起转为私藏。重新公开菜谱不会自动公开旧私藏。骄傲宣言由记录者亲自写，私稿可留空，公开前必填。详见[家庭记忆协议](docs/protocol.md#optional-memories)。

## Mobile web

Open [the mobile web checklist](docs/mobile-web.md) for public links, preview checks and device coverage. Public reading works without an account, app or installation. The first release targets the web. Native clients and PWA installation are outside the launch path.

## Run locally

Use Python 3.13 with SQLite FTS5. Run from the repository root. The local setting is for loopback development only.

```sh
python3.13 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
export LOCAL_DEV=1
python manage.py migrate
python manage.py runserver 127.0.0.1:8765
```

To try a private preview without an AI account, open [the interview](http://127.0.0.1:8765/start/) and select [this fictional draft](kitchen/fixtures/chatgpt-split-draft.txt) in step 03. The preview should show 回家小碗 and the questions still open. Close it without saving. Never publish test submissions.

Open [the interview](http://127.0.0.1:8765/start/). Sign in or create a family album. Copy the [English](static/interview.txt) or [Chinese](static/interview-zh.txt) instructions into an ordinary new chat. Answer in everyday language. At any time, paste the separate [English](static/export.txt) or [Chinese](static/export-zh.txt) export instructions into the same chat. If validation fails, copy the suggested correction into that chat and import the replacement reply. Paste the whole reply or upload its text file. Edit as needed, choose what to publish and save. Write your own line of pride before publication. Add a complete updated document later, keeping each version. No extensions, agent, API key or knowledge of the file format required. A second household can leave a Star, share a recreation, raise a clarification or propose a variation. Use separate browser profiles. No demo families are seeded.

A family can request private correspondence from a public recipe. The other family sees a preset reason and decides whether to accept. Only then can the two managers exchange asynchronous letters. No presence indicators, read receipts or instant chat. Private mail is excluded from recipe exports and machine translation.

## Check the release

**Public launch requires [mainland direct access](docs/mainland.md).** All three carriers must pass on real phones in WeChat and system browsers without a proxy. Local tests alone cannot clear this requirement.

```sh
python -m pip install -r requirements-dev.txt
python -m playwright install chromium webkit
python manage.py collectstatic --noinput
python manage.py makemigrations --check --dry-run
python manage.py test kitchen kitchen.browser kitchen.browser_direct
python ops/smoke.py
ruff check album kitchen ops
```

Browser tests use throwaway households and simulated AI replies. The smoke test creates a temporary database, verifies a backup restore, then runs Gunicorn on loopback with production settings and a simulated TLS proxy header.

- [Ordinary chat trials and private previews](docs/chat-trials.md)
- [Protocol and content permissions](docs/protocol.md) · [External interview skill](static/SKILL.md)
- [Deployment and recovery](docs/operations.md)
- [MIT license for software](LICENSE). Family content stays outside the repository. Never commit photos, notes, secrets or production data.

The interface supports Simplified Chinese, English, Spanish, Italian, French, Japanese, Portuguese, German and Korean. The site follows saved or browser preferences. Album managers can choose a separate reading language. Recipes open in a matching family translation when available. Readers can switch to the original or another version. Memories open in the original language. Only public discovery cards can request [background translation](docs/cover-translation.md) for titles, quotes and custom relationship labels. [Ingredient search](docs/search.md) uses local multilingual terms and author translations. A copy button prepares a request for the reader’s own chat. Families choose languages and copy a prompt to their own chat. Paste the reply or upload its text file and review each line. Translation submissions include English unless the original is English. Other languages are optional. Readers and families never enter credentials.

[Explore family dishes](/docs/search.md) at `/search/`. SQLite with FTS5 is required.

## Open formats

[Interview draft](docs/interview.schema.json) · [Cooking notes](docs/recreation.schema.json) · [Recipe export](docs/schema.json)

Use the draft schema for ordinary AI chat replies. The recorder writes the pride statement directly on the site. See [the protocol](docs/protocol.md) for examples, version binding and consent rules.

## Contribute

[一起参与 · Contributor guide](CONTRIBUTING.md) · [反馈使用问题 · Report a problem](https://github.com/glorialiu86-echo/mamas-recipe/issues/new?template=experience.yml) · [自动检查 · Verify](https://github.com/glorialiu86-echo/mamas-recipe/actions/workflows/verify.yml)

Open a focused issue or pull request with reproduction steps and tests. Keep feedback kind and specific. Do not publish personal information. Preserve provenance, positive-only recognition, consent and original measurements. Use the in-site report form for family content concerns.
