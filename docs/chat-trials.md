# 从普通对话带回一页家常菜

在手机上打开 `/start/`，复制[中文](../static/interview-zh.txt)或[英文](../static/interview.txt)指令，贴进新对话。先问家人愿不愿意。随时点「整理菜谱」，把[中文](../static/export-zh.txt)或[英文](../static/export.txt)指令贴回原对话。回到网页，粘贴整段回复或选一个文字文件，点「预览」。格式有误时，复制修正指令贴回原对话，再导入新回复。真实采访时请先考虑外部聊天服务的数据处理方式，避免发送无关的私人资料。

## 接着采访时核对遗漏（2026-12-26）

更新自己的菜谱时，预览会展开新版整项没写的内容。如果食材条目、同名食材的用量、单位、计量原话或测量依据减少，或步骤条数减少，也会展开前后对照。改名、合并步骤和主动删除都可能触发提醒。等量改写仍需自己读一遍。网站不会补写、覆盖或阻止私藏。

需要重新整理时，点「复制修正指令」贴回原对话。复制内容只包含待核对的字段名、核对要求及导出协议，不携带两版菜谱的值。新对话里没有旧记录时，先回更新页核对要分享的旧资料。别人家的做法和改进建议不参与这项检查。

本地回放 ChatGPT 两份计量样本，在更新样本中人为移除一处原话，验证提示后重新导入完整样本。320 像素中文 Chromium 实测剪贴板，日语 WebKit 模拟剪贴板不可用。未把人为修改的样本发给模型，未验证第三方模型实际纠错率。运行 `python manage.py test kitchen.browser.ChatImport.test_recheck_missing_family_measure kitchen.tests.Journey.test_recheck_partial_revision_without_sending_family_data`。

## 西班牙语复现、中文食材（2026-12-26）

Gemini 未登录普通对话。以西班牙语界面的复现指令、模拟菜谱 17 的第 1 版开始。原料依次为黄瓜、盐，盐只记「两根手指捏一撮」。未提供份量、步骤或地点。第一问使用了西班牙语，但一次问了过多可选细节。输入以下为虚构反馈。

> Prueba ficticia. En vez de pepino usé calabacín porque no había pepino. Me quedó crujiente. No tengo más datos. Confirmo estos hechos, genera el registro ahora.

[可见回复](../kitchen/fixtures/gemini-practice-es.txt)保留了菜谱与版本编号，把西葫芦对应到第 1 行黄瓜，保留替换原因与口感。没有把未提到的盐标为移除。此后收紧首问，要求只问实际做法与结果，未声称所有聊天模型都会遵循。

运行 `LOCAL_DEV=1 python manage.py test kitchen.test_practice kitchen.test_cooking kitchen.browser.MobilePractice`。独立测试库中从游客复制教学指令开始，注册后返回同一版，使用这条回复测试误入原料顺序颠倒的第 2 版、返回第 1 版预览、亲自确认替换、发送尝试记录。另用 WebKit 回放文件上传及多项变化。没有向内测站投稿。

## 日语采访、中文原话（2026-12-26）

在未登录的 Gemini 普通聊天中，用日语界面的「取材を始める」指令开始。它先用日语询问家人是否同意记录和分享。提供以下虚构笔记，要求提前收工。

> はい。同意済みの架空のテストです。家族の確認済み原語は中国語です。署名と料理名と材料は「外婆」「拌黄瓜」「黄瓜」。ほかの確認済み材料は「盐」、量は本人の言葉で「两根手指捏一撮」。地域はまだ聞いていません。記憶は記録しません。今日はここまで。下書きにしたいです。

Gemini 提醒复制「レシピをまとめる」。把同一页的整理指令填回原对话，编辑器转换了列表符号。将[最终可见回复](../kitchen/fixtures/gemini-ja-zh.txt)原样粘贴到本地预览，无需修正。界面为日语，外婆、拌黄瓜及两根手指捏一撮均为中文。地点、步骤、精确用量和宣言留空。未注册、保存或发布。内置浏览器自动化读取剪贴板为空，此次用「確認」打开完整指令。不能据此断定真机跨应用复制的结果。

中文和英文沿用独立原稿。其他七种界面语言提供本地化采访开场，复用英文规则和协议，并明确对话语言不作为家人口述语言或传承地的依据。此轮仅在 Gemini 实测日语。运行 `python manage.py test kitchen.test_guest.InterviewLanguages kitchen.browser.MobileInterviewLanguage` 重放访客导入、同一对话纠错、剪贴板可用和禁用两种路径。

## 家庭计量与补充导入（2026-12-25）

在 ChatGPT 临时聊天和 Gemini 未登录普通对话中分别粘贴中文采访指令。两者第一问均征求记录和分享资料的同意。提供同一份虚构笔记，明确不收录玩笑或故事，要求收工。将整理指令贴回各自对话。之后再说明另有清水、给出刻度和已确认的估算依据，要求整份更新。所有数值均为测试设定，不是烹饪建议。

| 对话 | 首稿 | 补充稿 |
| --- | --- | --- |
| ChatGPT | [原文](../kitchen/fixtures/chatgpt-measures.txt)保留花碗、秤和三项原话 | [更新](../kitchen/fixtures/chatgpt-measures-update.txt)保留原料顺序，清水标明估算 |
| Gemini | [原文](../kitchen/fixtures/gemini-measures.txt)保留实测和原话，额外追问芝麻准确重量 | [更新](../kitchen/fixtures/gemini-measures-update.txt)按补充说明移除追问，清水标明估算 |

按网页可见的完整回复转录，未修改字段，四份均直接通过本地访客预览。实测的熟玉米粒显示 18 g 和「抓一小把」，芝麻只有「撒一点」。补充后清水显示「约 90 mL」「AI 估算」及原话。ChatGPT 显示已复制时，自动化剪贴板仍读到上一次的口述，因此不把本次试用当作系统剪贴板或真机切换应用的验证。

针对多余追问，指令改为认可非数值用量。在新的 Gemini 对话中使用同一份首稿笔记，[第二次](../kitchen/fixtures/gemini-measures-recheck.txt)没有追问重量，但工具中漏掉了秤。补充逐项核对实际工具、禁止根据数字反推工具的指令。[第三次](../kitchen/fixtures/gemini-measures-tools.txt)保留花碗和秤，也没有再问重量。两次均在本地直接导入。最后一轮指令只在 Gemini 复测，不能保证模型每次表现一致，仍要由家人核对。

离线重放用 `python manage.py test kitchen.test_guest.GuestPreview.test_household_measure_replies kitchen.tests.Journey.test_interview_measurement_revisions`。六份回复都走访客预览，首稿与补充稿还在一次性测试数据库中验证手写宣言、分版保存、公开读取和历史导出。测试资料未作为真实投稿发布。

## 两段指令试用

[ChatGPT 临时聊天样本](../kitchen/fixtures/chatgpt-split-draft.txt)来自新版中文指令的虚构采访。第一轮只问家人是否同意记录和分享。告诉它奶奶指着无标签瓶子说“来一点儿”，没看见她倒，也不认识工具。它请我问奶奶瓶中物，没有猜调料。未补充答案，直接把整理指令贴回同一对话。可见回复全文原样导入访客预览，只有“回家小碗”、奶奶和三个待确认问题。内置浏览器测试中，聊天页显示已复制，但自动化读取剪贴板仍是上一次的指令，这次使用了可见正文。此试验没有验证跨应用系统剪贴板。

## 拆分前的普通聊天试用

下面用的都是虚构对话。保留模型回复的文字样本，便于离线重复测试。模型可能变化，单次表现不能代表所有版本。

- [ChatGPT 临时聊天](../kitchen/fixtures/chatgpt-draft.txt)使用站内中文指令。它先问家人是否同意记录和发送资料。我说奶奶拿着没标签的小瓶说「来一点儿」，自己不认识，也没看见她倒。它建议问「奶奶，您刚才手里那个小瓶子装的是什么呀？」我说奶奶正忙，确认了一句采访感受，请它先出草稿。它把瓶中物、是否加入和用量留作问题，单列采访感受。按界面可见回复转录，再用浏览器剪贴板粘贴测试。
- [Gemini 普通聊天样本](../kitchen/fixtures/gemini-draft.txt)来自此前试用。保留了未辨认的瓶子、工具和用量问题。本轮重放这份文件，未重新测试线上模型。
- Claude 尚未完成登录后的实测。小型本地模型 [Qwen](../kitchen/fixtures/qwen-draft.txt) 仅用于补充文件兼容性测试。

## 访客预览

网站在服务端解析文档。未登录预览不会创建家庭、菜谱或记忆记录。会话只保存随机绑定值。签名文档随页面返回，具有签名但没有加密，请勿转发预览页源码。正式服务需使用 HTTPS。半小时内在原浏览器从预览下方注册或登录即可继续。再次核对并点击私藏后才保存。若过期，需要重新带回原回复。

运行 `python manage.py test kitchen.test_guest kitchen.browser.GuestInterview kitchen.browser.ChatImport`。360 像素手机视口覆盖 Chromium 粘贴后注册和 WebKit 上传后登录。检查宣言空白、私人感受独立保存、过期或跨会话预览失效、纠错指令不夹带原文。这里没有调用在线模型，也没有模拟手机系统切换应用后回收网页的行为。
