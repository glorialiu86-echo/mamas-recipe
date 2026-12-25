# 家庭传承地和支持地

传承地说明谁家的手艺从哪里传来。任何家庭都能分享其他地方风格的菜。菜名、译名或食材相似的记录独立保存。检索结果不裁定发明权、归属或正宗程度。[后援会](tribute.md)按互动发生时的公开地域去重。

## 统一目录

- 国家和地区代码核对基准为 [GB/T 2659.1-2022](https://openstd.samr.gov.cn/bzgk/std/newGbInfo?hcno=FBCE39BE204B54F6F944092C209121F2)。项目中文目录参考[外交部国家和组织](https://www.mfa.gov.cn/gjhdq_676201/)和[国家和地区代码表](https://www.safe.gov.cn/xiamen/file/file/20250219/1f240e7c170e491dbfcb2dedbf084333.pdf#page=110)。后者仅作补充核对。
- 中国下设 34 个省级选项，包括中国台湾省、香港特别行政区和澳门特别行政区。参考[行政区划](https://www.locpg.gov.cn/2022-06/07/c_1211652713.htm)及[省级代码](https://www.cnipa.gov.cn/attach/0/3686c1b98353472382430d9088e1e96c.pdf#page=10)。旧代码 TW、HK、MO 只供识别旧数据或导入，聚合均计入 CN。
- kitchen/places.py 统一提供受控选项、别名、校验及展示。外语使用 django-countries、pycountry 的静态语言包和项目映射。城市可选文本只作家人确认的补充，不扩充分类和统计。无法识别的旧行政区不自动猜测，原始版本仍保留。

## 发布前复核

逐项核对届时官方名称、代码更新和各语言译名。第三方语言包不能代替官方核验。首版文字列表不绘制地理边界。引入第三方地图或公开地图前，依[地图管理条例](https://xzfg.moj.gov.cn/front/law/detail?LawID=421)核对适用的底图、审核和审图号要求。本记录不代表完成上线合规审批。

## 点赞时的距离

注册必填家庭国家或地区，选填省州。两地均取家庭公开属性，不用传承地补全。跨国按国家代表点估算。同国仅在双方省州已知且不同、参考点可用时估算，四舍五入至十公里。资料不足、同省州或距离过小时换用趣味文案。旧账号由管理员自行补充，不回填历史互动。

kitchen/region_points.json 取 [Natural Earth Admin 1](https://www.naturalearthdata.com/downloads/10m-cultural-vectors/10m-admin-1-states-provinces/) 的代表点，按唯一匹配的区划代码筛选并取一位小数，港澳台代表点来自下述 DSPL。仅用于近似距离，不引入边界、名称或隶属关系。

参考点来源为 Google for Developers 的 [DSPL countries.csv](https://developers.google.com/public-data/docs/canonical/countries_csv)，按 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) 归署。kitchen/place_points.json 仅保留项目目录中有可用数据的代码，去掉名称并将两轴各取一位小数。区划、别名和展示仍由本站统一目录决定。当前覆盖 238 个代码。按球面大圆距离估算并取整到百公里，不表示个人位置、行程或实际收到消息的距离。跨国代表点缺失或距离小于 100 公里时改用趣味文案。

首次成功写入点赞后，当前标签页短暂显示感谢，15 秒内不重复。sessionStorage 只保存上次播放时间。未启用脚本时保留标准表单和页面跳转。所有模板本地化，不生成或推测家人反应。
