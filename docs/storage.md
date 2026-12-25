# 图片与运行预算

截至 2026-12-25。首轮在现有主机的独立限额目录试运行。低流量时优先验证 B2 的直传兼容性和亚洲延迟，访问量较高时优先验证 R2。若要求数据固定在新加坡，先核实服务协议和备份位置，必要时采用同区 OSS 并重新询价。所有桶保持私有，不开通公共读或默认 CDN。

## 每月费用怎么来

运行 `python ops/costs.py`，或用 `python ops/costs.py 10` 模拟十倍浏览量。均为假设，未采购。每份平均 3 张照片，每张压缩 200 KB、缩略图 40 KB，另存 1 张暖色 200 KB，加上每月 5% 更新的临时文件保留一天。每份结构化数据暂估 16 KB，含版本的实际大小须抽样复核。每月每份浏览 20 次缩略图和 3 次大图，按全未命中计算。每次写入的 7 个对象各有 PUT、限长校验读取和桶内复制。另算每月一次完整导出。不包含开户首批导入、重试、税费、域名和人工。

|份数|数据库 GB|图片 GB|浏览出网 GB|校验及导出 GB|写 / 读次数|B2 美元|R2 美元|内地 OSS 元|内地 OSS + CDN 元|
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
|1 万|0.16|9.22|14|9.66|7 千 / 30.35 万|0|0|13.52|10.12|
|10 万|1.6|92.15|140|96.60|7 万 / 303.5 万|0.57|1.54|135.23|101.19|
|100 万|16|921.53|1400|966.00|70 万 / 3035 万|6.34|24.43|1352.28|1101.88|

- B2 标准价每 TB 6.95 美元，首 10 GB 免费，月均存量三倍内下载免流，超出每 GB 0.01 美元。这里使用的 A/B/C 请求免费。北美和欧洲机房给亚洲的时延要实测。十倍浏览量时三档约 1.22、12.77、128.35 美元。[价格](https://www.backblaze.com/cloud-storage/pricing) · [请求](https://www.backblaze.com/cloud-storage/transaction-pricing) · [地区](https://www.backblaze.com/docs/cloud-storage-data-regions)
- R2 Standard 按 2027 年 1 月新订阅每 GB 月 0.0185 美元，免 10 GB、100 万 A、1000 万 B，超额整单位向上计费，每百万 4.50 和 0.36 美元，出网免费。十倍浏览约 0、6.58、98.95 美元。预签名走 S3 主机名，不能直接换成自定义 CDN 域名。[定价](https://developers.cloudflare.com/r2/pricing/) · [签名限制](https://developers.cloudflare.com/r2/api/s3/presigned-urls/)
- OSS 使用官方杭州示例作内地基准，每 GB 月 0.15 元，外网高峰 0.50 元，GET 和 PUT 每万 0.01 元。是假设价，新加坡、上海及实际资源包须单独核价。假设浏览流量全部可公开加速、命中率 80%，CDN 每 GB 0.24 元，回源每 GB 0.15 元，静态 HTTPS 超过 500 万次每万 0.05 元。私图、导出和校验不走 CDN。仅在能先鉴权、控制缓存键并及时撤回时考虑此项。云端图片处理可能增加处理量、读取和出网费用，首版用浏览器完成。[OSS 计费示例](https://help.aliyun.com/zh/oss/billing-examples/) · [HTTPS](https://help.aliyun.com/zh/cdn/product-overview/billing-of-https-requests-for-static-content) · [图片处理](https://help.aliyun.com/zh/oss/user-guide/overview-17/)
- 这些是对象账单。整站月增量还需加主机超额流量、独立备份容量和计算超量。假设每份每月另有 4 次 40 KB 的页面及 23 次 1 KB 的跳转，应用另出网约 1.83、18.3、183 GB，静态资产冷启动另计。本地盘模式再加浏览及异地备份流量。一次完整备份需约 9.36、93.6、936 GB，另加历史及加密开销。若按每 GB 月 0.00695 美元预算单份异地容量，不复用免费额，约加 0.07、0.65、6.51 美元。价格仅作比较，备份必须单独控制权限。按月估算不代表可接受一个月的数据损失。
- 现有主机配额内应用和 SQLite 新增租金为零，不能推断有无限免费带宽。SQLite 单写入者，1 万份先用本地盘和 SQLite，10 万份按假设已接近数据库 2 GB 上限，提前压测写等待、备份时长和索引。100 万份超出此配置，不承诺单机承载。在原有资源内重新评估独立 PostgreSQL 实例与磁盘，超限就暂停扩容并征求授权。托管数据库增加固定成本和外部依赖，首版不选。[SQLite 并发](https://www.sqlite.org/wal.html) · [主机超额流量](https://help.aliyun.com/zh/simple-application-server/product-overview/billable-items)

## 直传与权限

浏览器每批最多 10 张共 10 MB，单张最多 2400 万像素。JPEG 大图最长边 1440、上限 600 KB，缩略图 480、100 KB，选暖色时另存 600 KB 以内的滤镜版。正常流程不传原片。无脚本时仅本地盘允许服务端压缩。相册按家庭默认每天 40 张、总共 250 MB，未完成申请也占用配额。全站默认预留总额上限 5.5 GB（PHOTO_PROJECT_CAP），包括待确认对象。切换到更大容量前需复核预算并调整此值。当前写入时汇总文件大小，放大规模前改用增量计量。临时对象、版本历史和重放流量还须在供应商侧限额。按需加载缩略图。私图先检查所有权，公开图检查当前可见范围。私有对象签名 60 秒，已签发的链接在过期前仍能使用。不得把链接写入公开分享卡或日志。

使用专属 PHOTO_BUCKET、PHOTO_ENDPOINT、PHOTO_STYLE、PHOTO_REGION、PHOTO_ACCESS_KEY 和 PHOTO_SECRET_KEY。凭证仅能读取与写入该桶 incoming/ 和 photos/ 中的必要对象，单独给清理任务删除权限。禁用公共 ACL。CORS 仅允许独立站 HTTPS 来源的 PUT、GET 与 Content-Type。对 incoming/ 设置一天过期，检查版本及删除标记保留费。浏览器获得绑定长度和类型的 180 秒签名，应用按申报上限读回压缩版，完整解码每个 JPEG，校验尺寸、格式及常见元数据，再按 ETag 条件复制到最终路径。解码无法识别画面语义，客户端仍然直接上传到对象存储。每次切换厂商都要实测签名长度限制、错误 ETag 拒绝、私有默认值、跨域、撤回、缩略图和导出。OSS 还需检查默认端点、域名和签名兼容性。[OSS 端点限制](https://help.aliyun.com/zh/oss/publicendpointforbidden-error-when-upload-object) · [B2 复制](https://www.backblaze.com/apidocs/s3-copy-object)

每日检查 `python manage.py clean_photos`。停写复核后加 `--apply` 清理超过一天、没有版本、记忆或复现引用的对象。中断写入可能留下无数据库记录的磁盘文件，需另外对照清单。桶访问和用量告警独立配置，告警不能当硬限额。迁移、更换桶、备份和复原见[运维手册](operations.md)。
