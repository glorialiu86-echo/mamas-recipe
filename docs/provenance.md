# 家庭传承地和支持地

传承地说明谁家的手艺从哪里传来。任何家庭都能分享其他地方风格的菜。菜名、译名或食材相似的记录独立保存。检索结果不裁定发明权、归属或正宗程度。[后援会](tribute.md)按互动发生时的公开地域去重。

## 统一目录

- 国家和地区代码核对基准为 [GB/T 2659.1-2022](https://openstd.samr.gov.cn/bzgk/std/newGbInfo?hcno=FBCE39BE204B54F6F944092C209121F2)。项目中文目录参考[外交部国家和组织](https://www.mfa.gov.cn/gjhdq_676201/)和[国家和地区代码表](https://www.safe.gov.cn/xiamen/file/file/20250219/1f240e7c170e491dbfcb2dedbf084333.pdf#page=110)。后者仅作补充核对。
- 中国下设 34 个省级选项，包括中国台湾省、香港特别行政区和澳门特别行政区。参考[行政区划](https://www.locpg.gov.cn/2022-06/07/c_1211652713.htm)及[省级代码](https://www.cnipa.gov.cn/attach/0/3686c1b98353472382430d9088e1e96c.pdf#page=10)。旧代码 TW、HK、MO 只供识别旧数据或导入，聚合均计入 CN。
- kitchen/places.py 统一提供受控选项、别名、校验及展示。外语使用 django-countries、pycountry 的静态语言包和项目映射。城市可选文本只作家人确认的补充，不扩充分类和统计。无法识别的旧行政区不自动猜测，原始版本仍保留。

## 中国省级名称

34 个省级选项沿用同一份代码目录。名称表在 [places.py](../kitchen/places.py)，参考 [Unicode CLDR 49 分区名称](https://github.com/unicode-org/cldr/tree/release-49/common/subdivisions) 并按项目地域规范调整。[数据许可](../kitchen/CLDR-LICENSE.txt) 随分发包保留。CLDR 只用于辅助本地化，行政层级、选项及统计归属由项目目录决定。

- 山西写作 Shanxi，陕西写作 Shaanxi。韩语采用带汉字的 [산시(山西)성](https://kr.china-embassy.gov.cn/kor/sgxx/202111/t20211103_10440618.htm) 和 [산시(陝西)성](https://kr.people.com.cn/203114/205803/205895/index.html)。仅凭相同读音无法判定时请记录者选择。日语的[陝西省](https://jp.china-embassy.gov.cn/jpn/zt/xbdkf/xbgk/200402/t20040205_1988671.htm) 和中文的陕西省指向同一条目。
- 新疆和西藏的拉丁字母展示名分别使用 Xinjiang 和 Xizang。保留旧版无歧义写法作为输入别名。浙江省在日语保留省字，韩语使用[저장성](https://kr.china-embassy.gov.cn/kor/sgxx/202604/t20260429_11902350.htm)。
- 按完整省名检索无结果时不对已识别的省名猜测近似拼写。更换名称表后运行 `python manage.py rebuild_search`，清除旧版搜索别名。重建只读取当前公开版本，不改动历史内容或家庭的文字。

## 发布前复核

逐项核对届时官方名称、代码更新和各语言译名。第三方语言包不能代替官方核验。首版文字列表不绘制地理边界。引入第三方地图或公开地图前，依[地图管理条例](https://xzfg.moj.gov.cn/front/law/detail?LawID=421)核对适用的底图、审核和审图号要求。本记录不代表完成上线合规审批。

## 点赞时的距离

注册必填家庭国家或地区，选填省州。两地均取家庭公开属性，不用传承地补全。跨国按国家代表点估算。同国仅在双方省州已知且不同、参考点可用时估算，四舍五入至十公里。资料不足、同省州或距离过小时换用趣味文案。旧账号由管理员自行补充，不回填历史互动。

kitchen/region_points.json 取 [Natural Earth Admin 1](https://www.naturalearthdata.com/downloads/10m-cultural-vectors/10m-admin-1-states-provinces/) 的代表点，按唯一匹配的区划代码筛选并取一位小数，港澳台代表点来自下述 DSPL。仅用于近似距离，不引入边界、名称或隶属关系。

参考点来源为 Google for Developers 的 [DSPL countries.csv](https://developers.google.com/public-data/docs/canonical/countries_csv)，按 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) 归署。kitchen/place_points.json 仅保留项目目录中有可用数据的代码，去掉名称并将两轴各取一位小数。区划、别名和展示仍由本站统一目录决定。当前覆盖 238 个代码。按球面大圆距离估算并取整到百公里，不表示个人位置、行程或实际收到消息的距离。跨国代表点缺失或距离小于 100 公里时改用趣味文案。

首次成功写入点赞后，当前标签页短暂显示感谢，15 秒内不重复。sessionStorage 只保存上次播放时间。未启用脚本时保留标准表单和页面跳转。所有模板本地化，不生成或推测家人反应。
