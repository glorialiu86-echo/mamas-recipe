# 独立站上线前的地区核对

2026-12-25 的工程评估。域名由项目发起人自行购买，使用独立注册、DNS 和恢复渠道。建议普通通用顶级域名，并提前确认将来能否办理内地备案。源码许可证不授予照片、肖像、配方文本或私信的使用权。运营主体、所在地与服务对象尚待确认，以下不构成批准上线或个案法律意见。

## 新加坡主机，暂不接内地节点

- 按接入商的地域规则，纯境外源站和纯境外加速通常无需在该接入商办理内地 ICP 备案。开启内地 CDN 节点要重新检查。域名后缀本身不决定这一点。新加坡托管也不要求一定使用 .sg，选择当地后缀时另核申请资格和本地联系人。[阿里云备案地域](https://help.aliyun.com/zh/icp-filing/basic-icp-service/user-guide/icp-filing-server-access-information-check) · [加速域名](https://help.aliyun.com/zh/icp-filing/basic-icp-service/product-overview/use-alibaba-cloud-cdn) · [SGNIC](https://www.sgnic.sg/domain-registration/sg-categories-rules)
- 新加坡广播类许可规则区分个人活动和团体提供内容。核实实际运营者是否属于 Internet Content Provider，适用的自动类许可、内容准则、登记和下架要求。指定社交服务有单独名单，不能仅凭有站内信就推断适用或豁免。[广播类许可](https://sso.agc.gov.sg/SL/BA1994-N1) · [IMDA 指定名单](https://www.imda.gov.sg/-/media/imda/files/regulations-and-licensing/regulations/codes-of-practice/codes-of-practice-media/list-of-designated-social-media-services-subject-to-the-code-of-practice-for-online-safety.pdf)
- 若适用新加坡 PDPA，明确负责人员和公开联系渠道、收集目的与同意依据、撤回、访问更正、安全、保留与删除。检查境外对象存储、日志、备份、外部 AI 接收地及可比保护措施。建立泄露评估、通报和用户通知流程。[PDPA](https://sso.agc.gov.sg/Act/PDPA2012) · [PDPC 指引](https://www.pdpc.gov.sg/-/media/files/pdpc/pdf-files/advisory-guidelines/ag-on-key-concepts/%20advisory-guidelines-on-key-concepts-in-the-pdpa-17-may-2022.pdf)

## 内地源站或面向内地用户

- 内地非经营性网站上线前完成 ICP 备案，核实主办者、域名实名、接入资格及属地对个人主办互动社区的要求。按属地公安要求安排联网备案，深圳公开口径为开通后 30 日内提交。不得借用其他业务的主体或备案号。[工信部](https://www.miit.gov.cn/gyhxxhb/jgsj/cyzcyfgs/bmgz/xxtxl/art/2024/art_84a0cfa0ebd049bbbe751dca9a008e56.html) · [公安机关答复](https://ga.sz.gov.cn/ZT/HLWSYSQ/CJWT/content/post_11490792.html)
- 对信息发布、公开复现、点赞及站内信逐项核实真实身份、举报受理、审核、应急、记录保存与申诉要求。跟帖规定有适用范围，申请制私信不自动豁免。现有用户名密码无法证明真实身份。未明确适用条件前，不开放需实名的功能，不自行收集身份证。[反电信网络诈骗法第 21 条](https://hunca.miit.gov.cn/zwgk/zcwj/flfg/art/2025/art_df01b37cd979448d8c025ceeb9373920.html) · [跟帖规定](https://www.cac.gov.cn/2022-11/16/c_1670253725725039.htm) · [内容治理](https://www.cac.gov.cn/2019-12/20/c_1578375159509309.htm)
- 若境外处理旨在向境内自然人提供服务等，核实个人信息保护法第 3、53 条及境内代表要求。公开披露和跨境提供分别评估单独同意、接收方告知、影响评估及出境路径。统计人数、数据类别和敏感性，不能拿菜谱份数套阈值。儿童、精确位置及可能涉及敏感信息的影像单独处理，不满 14 岁儿童需评估监护人同意及专门规则。[个人信息保护法](https://www.samr.gov.cn/zw/zfxxgk/fdzdgknr/bgt/art/2023/art_f374e8245320413181742e6d1baf4366.html) · [网信办出境问答](https://www.cac.gov.cn/2026-01/30/c_1771505108953002.htm)
- 外部 AI 整理和平台传播是不同环节。核实用户声明、显式标识、文件隐式标识查验和保留规则。当前画布重编码会丢失元数据，适用时须在压缩前完成来源识别并保留必要标记。本地生成的样图不能冒充真实家庭投稿。[标识办法答问](https://www.cac.gov.cn/2025-03/14/c_1743654685896173.htm)

## 仍须在正式上线前完成

确定运营者与可用联系地址、面向地区和数据处理清单，提供隐私通知、社区规则、无账号投诉入口、权利请求与账号删除渠道、未成年人保护、值守和申诉流程。明确每类数据保留期、备份清退和恢复后再次撤回处理。审阅 BYOK、普通聊天工具与转交家人资料的提示，测试撤回后的旧链接和平台预览。逐一验收真实域名、访问控制及移动网络体验。其他地区按实际推广范围另作核对。非商业、开源和不代管 AI 都不能替代这些确认。
