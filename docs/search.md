# 搜索与探索

在 `/search/` 输入「春节 番茄 鸡蛋」，或展开筛选。输入多个词时需要全部命中。骰子在当前结果中等概率选一份，清空筛选后可探索全部可见家庭。搜索结果按发布版本的记录 ID 倒序展示，首页原有的加权抽样独立运行。

- `q` 跨字段匹配。可与 `title`、`ingredient`、`festival`、`country`、`region`、`family`、`relation`、`cook` 组合。每项最多 100 字符，合计 280 字符、12 个词。加上 `random=1` 可直接打开随机一份。
- 每本只检索当前可见的最新获准版本。用结构化食材名称、家庭确认的节日或主题和亲属关系、公开署名与地区建索引。保留菜名和食材的原文、已保存译文。家庭记忆、来信、宣言、操作步骤和图片均不进索引。隐藏、撤回和屏蔽在查询时再次过滤。
- 搜索复用已缓存的公开封面菜名与自定义称呼，家庭提供的菜名译文优先。称呼译文只用于检索，不决定节日专题归属。搜索索引不发起翻译请求。升级已有数据库时运行 `python manage.py rebuild_search` 纳入历史缓存。
- SQLite FTS5 以规范化后的单字符编码做短语匹配，支持中文单字、部分词和拉丁字母重音折叠。国家名称来自 django-countries，常见菜名、食材、节日、称谓和地区的多语别名见 kitchen/vocabulary.py。覆盖范围有限，无法推断未标注的节日。
- 没有直接结果时尝试拆分已知中文词组和单次拼写错误。候选限制为最多 800 个去重值和词表，每个词最多取 6 个近似写法。可能漏掉冷门词，也可能误匹配。界面会标出近似结果。

完整国家名和省州名优先按统一地域表解析。筛选 Virginia 不会带出 West Virginia，输入 Virg 仍可部分匹配。没有结果时，搜索和随机发现都不会把 Iran 纠正成 Iraq。其他字段的拼写容错仍可与地域筛选一起使用。

## 验证与维护

迁移 0015 需要 SQLite 启用 FTS5，迁移时会回填。常规保存自动更新。批量写入绕过 Django 信号或改变索引编码后，运行 `python manage.py rebuild_search`。运行 `python manage.py test kitchen.test_search kitchen.browser.MobileSearch kitchen.browser.MobileReading.test_first_visit_recovers_without_duplicate_translation` 检查多语匹配、可见性、翻页和随机跳转。

本机一次 Django 测试客户端测量使用 1 万份合成公开记录，同一个家庭，每份 6 种食材，共 13 万条标签，首页返回最多 18 张卡片。菜名「饺子」、食材 tomato、国家 China、关系 grandma、节日「春节」联合检索约 46 毫秒，食材 tomatto 约 27 毫秒。该测量不含网络或浏览器绘制，不能代表线上并发或真实数据分布。

地域筛选对应[家庭传承地](provenance.md)，不会合并不同家庭的同名菜。
