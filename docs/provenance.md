# 家庭传承地和支持地

传承地说明谁家的手艺从哪里传来。任何家庭都能分享其他地方风格的菜。菜名、译名或食材相似的记录独立保存。检索结果不裁定发明权、归属或正宗程度。[后援会](tribute.md)的支持地另行授权，注册无需填地域。

## 统一目录

- 国家和地区代码核对基准为 [GB/T 2659.1-2022](https://openstd.samr.gov.cn/bzgk/std/newGbInfo?hcno=FBCE39BE204B54F6F944092C209121F2)。项目中文目录参考[外交部国家和组织](https://www.mfa.gov.cn/gjhdq_676201/)和[国家和地区代码表](https://www.safe.gov.cn/xiamen/file/file/20250219/1f240e7c170e491dbfcb2dedbf084333.pdf#page=110)。后者仅作补充核对。
- 中国下设 34 个省级选项，包括中国台湾省、香港特别行政区和澳门特别行政区。参考[行政区划](https://www.locpg.gov.cn/2022-06/07/c_1211652713.htm)及[省级代码](https://www.cnipa.gov.cn/attach/0/3686c1b98353472382430d9088e1e96c.pdf#page=10)。旧代码 TW、HK、MO 只供识别旧数据或导入，聚合均计入 CN。
- kitchen/places.py 统一提供受控选项、别名、校验及展示。外语使用 django-countries、pycountry 的静态语言包和项目映射。城市可选文本只作家人确认的补充，不扩充分类和统计。无法识别的旧行政区不自动猜测，原始版本仍保留。

## 发布前复核

逐项核对届时官方名称、代码更新和各语言译名。第三方语言包不能代替官方核验。首版文字列表不绘制地理边界。引入第三方地图或公开地图前，依[地图管理条例](https://xzfg.moj.gov.cn/front/law/detail?LawID=421)核对适用的底图、审核和审图号要求。本记录不代表完成上线合规审批。

## 点赞时的距离

直接点星无需提供地点。选择「带上地域点赞」时，只有当前点赞明确授权公开统计的国家或地区和当前公开版本的家庭传承地会参与估算。不会从其他来信、过往点赞、住址、语言、账号或网络地址补全。授权只属于当前点赞，撤赞同时删除授权。事后补录只更新统计，不重播庆祝。

参考点来源为 Google for Developers 的 [DSPL countries.csv](https://developers.google.com/public-data/docs/canonical/countries_csv)，按 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) 归署。kitchen/place_points.json 仅保留项目目录中有可用数据的代码，去掉名称并将两轴各取一位小数。区划、别名和展示仍由本站统一目录决定。当前覆盖 238 个代码。按球面大圆距离估算并取整到百公里，不表示个人位置、行程或实际收到消息的距离。缺失代表点、属于同一地区或计算结果小于 100 公里时使用普通感谢。

首次成功写入点赞后，当前标签页短暂显示感谢，15 秒内不重复。sessionStorage 只保存上次播放时间。未启用脚本时保留标准表单和页面跳转。所有模板本地化，不生成或推测家人反应。
