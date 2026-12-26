# 社区治理与工作量

2026-12-25 · 独立非商业项目。默认只在站内执行规则，审核服务调用量和费用均为零。没有国家管理员配额。

[上线前安全审计、实际覆盖及服务核价](safety-audit.md)

## 给家庭的约定

- 记录者不用懂厨艺。请保留「不知道」「一把」等原话，不要为了通过审核猜用量。菜谱有疑问，优先提问、纠错、记录独立复现、提交修订版。Stars、复现成功、用词专业程度、照片数量都不能证明安全或决定违规。食品安全提醒有专门的公开来信类型，迫切风险请同时举报。
- 每个公开版本、复现、来信和单条公开记忆都能匿名举报。在同一浏览器会话用页脚「举报回执」查看最近 20 项状态。相同对象和内容的未结案举报合并，补充理由合计约 8000 字封顶。举报量不会自动下架。私信举报须主动同意披露指定单封，自动结束通信，只由受信任维护者处理。
- 屏蔽后隐藏自己首页及来信区的对方投稿，停止双方新联系、公开来信、加星和直接分支互动。旧信保留，解除屏蔽不会自动重新开放旧通信。公开网址依然能直接访问，屏蔽不能代替撤回隐私内容。
- 明确违反基础安全规则的内容无法保存。疑似违规的公开投稿暂缓分享。家庭在「社区与申诉」补充信息、撤回申请或申诉。移除内容要给出理由，不能转发举报原文或身份。通过复核后仍需本人确认分享，维护者不能替家庭发布。菜谱撤回与独立公开的记忆分开处理。已被下载、另存或被外站缓存的内容需单独处理，已签发的图片链接仍可能在 60 秒内有效。

## 处理路径和权限

1. 导入仅接受限长 UTF-8 文本、无重复键的单份标准文档。发布再校验协议、字段、亲笔宣言、家庭授权和必需信息。草稿、未单独公开的图片和故事不会随菜谱提交复核。公开版译文的风险修改会被拒绝，保留旧版，可改正或提交修订版。
2. 新图片验证格式、解码、长度、尺寸、常见元数据和 JPEG 结束标志。浏览器直传时应用额外读回压缩对象做检查，最终对象在桶内条件复制。对维护者明确标记的违规图片做压缩版精确摘要比对，重复上传待复核。维护者明确确认禁用的原图会阻止相同文件的保存和展示。历史照片未批量补算摘要。换编码或裁剪会改变摘要，现有规则不能理解新图语义，无法可靠识别画面中的人、文字或侵权。没有向云审核商发送内容。
3. 对拟公开内容做 Unicode 归一化，检查外链、联系方式、部分中英文推广和威胁模式、重复违规内容和短时大量发布。家庭名在注册时检查。每 IP 每分钟 60 次写入、每小时 6 次注册尝试和 8 次公开举报。每家庭 10 分钟内第 13 次起暂缓、超过 30 次发布尝试限流。相同家庭对同版重复发送相同文字和类别的留言会合并，换图时先删除旧信。私信每小时 20 封，申请每天最多 5 家。计数为单进程短期缓存，重启或淘汰会重置，扩到多进程前须共享限流。共用出口的家庭可能误触限流。
4. 维护者在 /community/ 查看待处理项。紧急威胁、儿童风险、泄露私人地址、非自愿照片优先处理，必要时先限制可见性，按适用法规保全最少证据和报告。处理菜谱仅撤下相关版本，留言和记忆单独下架。已移除的内容不进入新的公开浏览、导出和荣誉统计。已复制到其他家庭的分支、引用和社交预览按具体权利请求另行排查。后台全书隐藏只用于紧急止损，须另行记录原因与申诉渠道。
5. 服务端重新核对对象和内容指纹。撤回、修改后失效的材料不能按旧决定发布。案件记录包含操作者、时间和状态转换。申诉优先交其他合格维护者，人员不足时记录利益冲突并安排复查。当前技术限制是不能处理自己家庭的案件，未强制两名维护者轮换。处理现场禁止将材料复制给外部 AI。
6. 运行 `python manage.py review_load` 查看语言、状态、数量和最早积压时长，不输出正文。语言按菜谱原话主语言分配，来信沿用所在菜谱的语言，不保证与实际留言一致。没有匹配志愿者时维护者照常接手。私信、记忆、申诉及未公开投稿不分派给志愿者。
7. 先由维护者处理。若某语言连续两周每周有 10 个以上可分派案件或普通案件等待超过 48 小时，可考虑招募熟悉该语言的志愿者。此为建议触发点，紧急风险不能等待。管理员在 /admin/ 的 Steward 设置普通账户、语言代码和过期时间，建议首次 30 天，到期复查或删除授权。不得给予 staff、superuser、服务器、存储、日志或备份权限。志愿者只能打开仍公开的匹配链接并提请优先查看，看不到举报原因、举报者、申诉文本或暂缓内容，不能直接处罚、恢复或访问后台。

## 每月工作量模型

当前选型以[每万份投稿对照](moderation-options.md)为准。运行 `python ops/moderation_costs.py` 可比较四种方式。中国站和国际站费用二选一，人工等值单列，仅中国站一栏合计人民币。图片按独立输入计数。

### 历史单图估算

复算下表用 `python ops/moderation_costs.py --legacy-mau` 或 `python ops/moderation_costs.py --legacy-mau 0.05`。假设每月公开提交量是月活的 20%，含版本、来信、复现和单独公开的记忆。合并后自动暂缓和举报共占 2%，每项 3 分钟，另有 10% 的案件进入一次申诉，每次 8 分钟。按 50 元每小时做等值预算，非招聘报价。未计入固定值守、紧急事件、翻译、私信举报、申诉外联及法务时间。

|月活|公开提交|初审件数|人工小时，2% / 5%|人工等值，2%|阿里标准|阿里多语言及出海|腾讯标准|
|---:|---:|---:|---:|---:|---:|---:|---:|
|1 千|200|4|0.25 / 0.63|12.67|0.60|1.20|1.18|
|1 万|2,000|40|2.53 / 6.33|126.67|6|12|11.80|
|10 万|20,000|400|25.33 / 63.33|1,266.67|60|120|118|
|100 万|200,000|4,000|253.33 / 633.33|12,666.67|600|1,200|1,180|

金额均为人民币。后三列是相互独立的假设选项，按每次提交平均 2 个已切分的文本计费单元和 1 张图片、各一个场景，对所有准备公开的内容机审。若只覆盖一成，按量部分约为表内一成，但漏检风险不同。月活不能直接换算审核量，上线后用实际公开提交、合并案件、超期数量及申诉改判率重新测算。若处理能力不足，先限制异常发布和新邀请，组织值班并重新评估资源，不能假设志愿者无限可用。

- 阿里云标准文本每万次 7.5 元，标准图片基线 15 元。多语言文本每万次 15 元，出海图片基线按高级档 30 元。多语言 PLUS 支持 38 种语言和多风险标签。图片可选通用基线、内容治理等不同场景。分别核对实际服务地区、长文本分段、额外模型及留存政策。[阿里云计费](https://help.aliyun.com/zh/document_detail/477720.html) · [多语言支持](https://help.aliyun.com/zh/document_detail/2938197.html) · [图片能力](https://help.aliyun.com/zh/document_detail/467826.html)
- 腾讯云数据万象支持图文、广告和违规检测。表内按首档每千条文本 2.2 元、每千次图片 1.5 元，图片多场景分别计费。实际请求粒度、存储、跨区流量、国际站价格和语种覆盖需单独核实。[腾讯云内容审核费用](https://cloud.tencent.com/document/product/460/58119)
- 首版不采购。将来若本地规则不足，先用获准的合成样本对照误拦和漏检，优先验证多语言和图片。接入需另行授权、告知及评估处理地点、删除和保留期限、分包商与跨境要求。只提交明确申请公开的最少内容，禁止扫描整个相册、备份、草稿或私信。将来若某地区强制依赖外部检测，服务异常时该地区必须暂缓发布。

## 上线前的地区检查

实际运营主体、用户所在地、对象存储和审核处理地需一并确认。不能仅因服务器在新加坡就认定只适用当地规则。见[地区核对表](regions.md)。

- 新加坡方向核对 PDPA 下目的告知、保护、留存、访问更正、跨境提供和事件处置。核实广播类许可、适用内容规范与主管机关要求。指定社交媒体服务的在线安全规范可用于对照举报和儿童保护流程，是否被指定需另查。[新加坡 PDPA](https://sso.agc.gov.sg/Act/PDPA2012?WholeDoc=1) · [IMDA 在线安全材料](https://www.imda.gov.sg/-/media/imda/files/regulations-and-licensing/regulations/online-safety/2025/online-safety-assessment-report-designated-social-media-services.pdf)
- 中国内地适用时，确认主办资格、备案、账号实名、发布及跟帖审核、巡查、应急、记录与报告、举报反馈和个人信息出境路径。当前用户名登录和本地规则无法证明满足全部要求。适用前置审核或其他义务的功能须完成对应措施后才可开放。[网络信息内容生态治理规定](https://www.cac.gov.cn/2019-12/20/c_1578375159509309.htm) · [跟帖评论规则](https://www.cac.gov.cn/2022-11/16/c_1670253725725039.htm)
- 上线前须公布有效的站外紧急投诉与申诉渠道、运营者及隐私负责人，确定未成年人保护和值守流程、数据保留期限、依法保全例外、备份清退及删除演练。匿名浏览器回执无法覆盖丢失会话或页面已下架的情况。现有规则不能替代地区合规评估。

[家庭传承地](provenance.md)不决定菜的文化归属。允许烹饪交流、史料讨论和事实纠错。仅有归属分歧不下架菜谱。民族攻击、地域歧视、人身攻击和恶意引战沿用举报与申诉流程，不仲裁发明权。

## 授权与上线核对

注册共用一处 [用户协议及隐私政策](../templates/terms.html)。变更实质内容时同步更新 kitchen.models.TERMS_VERSION，保留对应的 Git 版本。Confirmation 只记录家庭、用途、对应对象编号、时间和版本，不存身份证件或照片副本。家庭地域用于新互动，历史互动不倒填。上传保存和预览后公开分别记录。照片改回私藏后不再提供新的公开图片或海报。删除来信可撤下复现照片。公开页面的举报入口受理肖像撤回和侵权投诉。

正式上线前按运营地核定运营者、可联系的权利请求渠道、具体保存期限、备份删除周期、第三方处理与跨境情况及未成年人规则。若适用中国大陆法律，重点核对[个人信息保护法](https://www.cac.gov.cn/2021-08/20/c_1631050028355286.htm)第 14 至 17、25、27、29、31 条，尤其是家庭公开属性能否识别自然人、注册必要性与公开所需的单独同意。预览条款不可直接用作法律审定稿。

## 公开菜谱与教学

公开详情按 [Schema.org Recipe](https://schema.org/Recipe) 输出对应版本的原文，未明确的数值不推算。食材用 PropertyValue，步骤用 HowToStep，提示及条件保留原话。只在当前照片公开时给出图片链接。教学指令由用户复制到外部对话，参考[世卫组织食品安全五大要点](https://www.who.int/publications/i/item/9789241594639)。完成后可用同一版本的复现导入入口，仍需本人预览及提交。

## Recipe alignment

Only the recording family chooses Good (default), Evil or Neutral for a recipe.
The choice describes the recipe, never a person. It stays with the book across revisions,
outside the imported document. A change clears agreements with the old choice.
Family bars count distinct visible public recipes. Neither choices nor agreements
affect discovery, Stars or moderation.

Mother’s Day (second Sunday of May) and Father’s Day (third Sunday of June)
feature the Monday–Sunday week ending on that date, in Asia/Shanghai.
Topics such as `/search/?parent=dad&alignment=neutral` match the published
parent relationship using the existing vocabulary, without requiring holiday tags.
Only during the matching week can another signed-in family agree, once per book.
They can withdraw later. Topic links remain readable outside those weeks.

## Ingredients and personal feed choices

Maintain the multilingual ingredient rules in `kitchen/ingredients.py` with positive and negative tests.
Apply them only to actual ingredient names, including translations, and explicit preparation actions.
A pet is a possible intended eater in `conditions`. Titles, appearance, recipients, stories and diets
do not establish ingredient identity. For ambiguous ingredients, show a contextual reminder beside the single publishing confirmation.
Human tissue is unsupported even privately. Cat and dog meat may be kept privately where lawful
and cannot be published. Clearing a moderation case never overrides this rule.
After a policy change or upgrade run `python manage.py check_ingredients` before opening traffic.
This streams older revisions and reports a count only. Resolve any hits through existing operator
procedures without granting volunteers access to private records. It never deletes records.
Unlisted aliases and omitted ingredients may escape detection. Use existing reporting for missed cases.

Each album manager can edit a private comma-separated list for the home feed.
Only structured ingredient tags and their equivalents affect that viewer's draw.
Preferences have no effect on publication, ranking weights, search or other readers.
These filters cannot guarantee food allergy safety.
