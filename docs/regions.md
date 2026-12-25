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

## 大陆直连发布复核记录（2026-12-25）

[三网实测和发布检查](mainland.md)与以下事项均需通过。当前没有可核验的主办人确认、属地意见或数据保护评估记录。各项均待复核。

1. **运营主体**。记录实际决定服务目的和数据处理方式的个人或组织、所在地、联系与投诉渠道、云资源及域名授权关系、审核负责人。个人能买域名不能证明具备互动平台运营资格。不得默认挂靠其他公司。按实际运营地核实跨境服务、个人可否主办含投稿与私信的社区、是否涉及专项许可和公安联网备案。新加坡侧按前述 IMDA 与 PDPA 范围另审。
2. **备案适用性**。[工信部办法第 2、5 条](https://www.miit.gov.cn/gyhxxhb/jgsj/cyzcyfgs/bmgz/xxtxl/art/2024/art_84a0cfa0ebd049bbbe751dca9a008e56.html)覆盖境内非经营性互联网信息服务。[阿里云境外服务器规则](https://help.aliyun.com/zh/icp-filing/basic-icp-service/user-guide/required-materials)下仅新加坡节点无需在该接入商备案。实际主办地和服务形态仍须核对。接入内地源站或[含内地加速节点](https://help.aliyun.com/zh/edge-security-acceleration/dcdn/user-guide/change-the-accelerated-region)前先确认备案、域名实名和主体匹配。
3. **内容治理**。对照[账号规定](https://www.cac.gov.cn/2022-06/26/c_1657868775042841.htm)、[跟帖规定](https://www.cac.gov.cn/2022-11/16/c_1670253725725039.htm)和[生态治理规定第 9、16 条](https://www.cac.gov.cn/2019-12/20/c_1578375159509309.htm)核定适用范围。已实现举报回执、屏蔽、部分风险拦截、复核与申诉，仍需验证真实身份要求、公开规则、巡查排班、紧急下架与报告、证据留存、申诉时效和账号注销。单独核实点赞、公开复现、私信及 AI 标识。适用而未满足的功能不得开放。
4. **个人信息与跨境**。按[个保法第 3、25、28–31、38–40、53、55–56 条](https://www.samr.gov.cn/zw/zfxxgk/fdzdgknr/bgt/art/2023/art_f374e8245320413181742e6d1baf4366.html)区分境外直接向境内自然人提供服务与境内处理者向境外提供数据，逐条认定实际链路。前者符合第 3 条第 2 款时，应在境内设专门机构或指定代表并报送。后者核实接收方、权利行使方式、告知、单独同意与出境路径。公开披露、敏感信息及向境外提供等先做影响评估，报告和处理记录至少保存三年。家庭提交者不能代替所有被摄者作出授权。列出账户、IP、家庭关系、照片、故事、私信、举报、日志、备份和自选 AI 的接收方、地域、访问者、保存期限及删除验证。
5. **路径判断**。按[跨境规定](https://www.cac.gov.cn/2024-03/22/c_1712776612187994.htm)与[网信办问答](https://www.cac.gov.cn/2026-09/11/c_1790876549989064.htm)先排查重要数据、关基身份与适用豁免。一般非关基、无重要数据、无其他豁免时，自当年 1 月 1 日累计普通个人信息不足 10 万人且不含敏感信息，可免三类出境手续。普通信息 10 万至不足 100 万人或敏感信息大于零且不足 1 万人，走标准合同或认证。普通信息达到 100 万人或敏感信息达到 1 万人走安全评估。以触发的较严格路径为准。程序豁免不免其他保护义务。普通照片不能一概定为生物识别数据，涉及不满 14 岁儿童的信息属于敏感信息，须有监护人同意及专门规则。

## mamasrecipe.fans 的备案判断（2026-12-25）

腾讯云域名详情显示个人已实名，当前登录账号的既有备案主体是企业，未将该项目加入其备案。工信部[中国互联网域名体系](https://domain.miit.gov.cn/chinayu.jsp)已列出 .FANS。后缀在列不代表网站或主办者已获批。

当前仅在新加坡做 SSH 内测，未使用中国内地接入或加速，无需为此发起 ICP 备案。[实际接入商的境外节点规则](https://help.aliyun.com/zh/icp-filing/basic-icp-service/user-guide/required-materials)及[腾讯云备案条件](https://cloud.tencent.com/act/pro/mobile-beian)均将境外服务器排除在内地备案资源之外。域名在腾讯云购买不会自行产生腾讯云接入关系。

若将来使用内地接入，先按真实功能和主办者所在地核实个人主办资格。[腾讯云论坛类网站答复](https://cloud.tencent.com/document/faq/243/19628)对个人主办有明确限制。是否属于该类别需结合投稿、回复、点赞和私信向实际接入商及属地通信管理局核定。不得将互动社区按静态个人主页申报，不使用无关企业的备案或云资源。独立个人持有域名不等同于已确定平台运营主体。
