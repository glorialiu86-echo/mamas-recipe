# 一起做一本家庭菜谱 · Contribute to Mama’s Recipe

只要能告诉我们「我在这一步卡住了」，就能帮上忙。可以用你熟悉的语言[反馈使用问题](https://github.com/glorialiu86-echo/mamas-recipe/issues/new?template=experience.yml)，也欢迎建议一句更自然的翻译。

A short description in your own language helps. [Report a problem](https://github.com/glorialiu86-echo/mamas-recipe/issues/new?template=experience.yml) or suggest a translation. For a new idea, describe what the family wants to do.

**GitHub 上的讨论和文件都是公开的。** 请用虚构资料，别上传家人照片、采访原文、相册链接、邀请信息或账号凭据。真实菜谱请留在家庭相册里。内容举报、肖像撤回和申诉走站内入口。

**GitHub is public.** Use fictional data. Keep photos, transcripts, links to albums, invitations, credentials, request logs and backups out of issues and contributions. Use the site for family submissions, content reports, withdrawal and appeals.

## 试一次 · Try one interview

1. [本地启动 · Start locally](README.md#run-locally). Open [the interview](http://127.0.0.1:8765/start/) without signing in.
2. 在第 03 步选择[虚构回复](kitchen/fixtures/chatgpt-split-draft.txt)。In step 03 select the same file. No account or AI service is needed.
3. 确认菜名是「回家小碗」，瓶里装了什么、放多少、用了什么工具，仍要问奶奶。Check that all three questions remain open. The preview must not guess an ingredient, amount or tool.
4. 不要公开测试内容。Close the preview without saving or publishing.

## 改代码 · Change the software

Keep a pull request focused on one family task. Explain what failed and include a small regression test when possible. The [protocol](docs/protocol.md) defines what a family can export. Preserve the original words, uncertainty, permissions and version. A recorder writes their own line of pride.

With the local environment active, install the [test dependencies](requirements-dev.txt) and choose a focused check.

```sh
python -m pip install -r requirements-dev.txt
export LOCAL_DEV=1
python manage.py collectstatic --noinput
python manage.py test kitchen.test_guest kitchen.tests.Journey.test_public_schema_matches_files
```

For a phone layout change, check a narrow screen and a second language. Use synthetic content and note whether you tested on a device or in a browser emulator. For changes to access or sharing, check a second household and a signed-out visitor both before and after withdrawal.

See [release checks](README.md#check-the-release) for the full test suite. [Verify](.github/workflows/verify.yml) runs on the public repository for pull requests and pushes to main. It uses temporary databases, simulated model responses and local test media. Its encrypted restore test uses disposable keys and the `age` command. No deployment or production credentials are needed.
