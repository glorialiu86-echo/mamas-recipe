# 新加坡隔离测试环境

2026-12-25 已在现有主机部署公开仓库提交 `66e442e` 的独立副本。只接收合成测试资料。正式发布仍关闭。企业备案未变。

## 受限内测升级（北京时间 2026-12-25 22:53）

- 从 `6ee9e5b` 升级至 `66e442e`。按公开 Git 树打包应用目录，新增 pycountry 24.6.1，只安装在项目虚拟环境。检查包摘要、全部依赖版本、临时数据库副本迁移及页面响应后，仅停止本项目两个服务和套接字，完成备份、目录切换、迁移至 0023、重建搜索索引和重启。没有更改 DNS、证书、Caddy、内测授权、过期时间、地域或网络限制。未启用外部模型、对象存储或额外服务。
- 管理员私有回滚目录 /srv/mama-before-66e442e 保存原程序、静态资源、REVISION 和切换前的一致性 SQLite 快照。原库 0011、新库 0023 均复核正常，新库外键完整。保留原媒体卷。回退前先停止两组服务和套接字，另存当前库和代码，核对切换后的数据及媒体变化，不得直接覆盖新增记录。旧代码需搭配旧快照。不要修改共享业务服务。
- 两个入口均已启动。未认证的 HTTPS 根路径返回邀请页，注册及条款被挡在入口外，后台 404。运行 `ops/preview/check.py` 在 Chromium 与 WebKit 手机视口检查受限入口、静态资源字节、分割模型和 WASM 的响应头、肖像条款、两份普通聊天样本文本或文件导入、注册表单和 34 个省级选项。没有提交注册，未发布内容。此轮未在远端注册和上传新照片，未在真机或大陆三网验收。测试后删除本轮临时传输包和候选数据库。

## 手机内测入口（2026-12-25）

仅根域 https://mamasrecipe.fans/ 使用 DNSPod 免费版 A 记录，TTL 600。现有 Caddy 按主机名将 HTTP 重定向至 HTTPS，自动管理 Let’s Encrypt 证书。根配置仅增加独立的 /etc/caddy/mama-preview.conf 导入项。无新增主机或 CDN，未改其他域名。热加载后原有站点响应、进程号和重启次数不变。

- 另设 mama-preview.socket 和 mama-preview.service，仅 /run/mama-preview.sock 供 Caddy 访问，0600。复用下述隔离实例的数据卷和运行环境。/srv/mama-preview/gate.py 在进入应用前核对测试码或安全 Cookie。所有路径受限，管理后台关闭。测试码不写入 URL 或仓库。
- 本轮到北京时间 2027-01-01 19:52:10 结束，届时已授权和新请求均返回 410。只在 root 私有的 /etc/mama-preview.env 管理 PREVIEW_CODE 和 PREVIEW_UNTIL。提前撤销全部访问可停止这两个 preview 单元。更换测试码并重启 preview 服务会令先前的入口 Cookie 失效。未设置重启主机后自动开启。切勿将公网代理切换到 SSH 专用套接字。
- 用开发环境运行 `python ops/preview/check.py`，在终端隐藏输入测试码。首次浏览器测试发现 no-referrer 导致表单来源为空被拒，改为 same-origin 后 Chromium 和 WebKit 在公网通过测试码、首页、导入与注册页检查。真机及微信尚待实测。微信抓取预览时没有测试凭证，不能看到受限菜谱内容。
- 下线时保持拒绝访问直至解析缓存失效。若撤除解析，仅删除本次新增的根 A 记录。随后核对共享配置，只移除本项目的导入项并验证后热加载。不要回写整份旧配置。

## 最初的 SSH 隔离环境

- 域名 `mamasrecipe.fans` 已个人实名，DNSPod 两个权威节点当时均无根域 A/AAAA 记录。当时仅作为 Django 允许的 Host。后续变更见上方手机内测入口。
- 现有 SSH 管理用户经权限 0600 的 /run/mama-stage.sock 访问。systemd 传递套接字，应用使用无登录独立系统用户，私有网络命名空间，仅允许 AF_UNIX。无主机 TCP 监听，无对象存储密钥。不要把该套接字直接接到公网。
- /srv/mama-stage 下是只读代码、静态文件以及项目独立 Python 3.13.18 和虚拟环境。提交号保存在 REVISION。/etc/mama-stage.env 仅 root 可读。不要将其内容粘贴到工单或提交入库。
- /var/lib/mamastage/db 和 media 分别挂载独立 512 MiB、1 GiB 稀疏镜像，nodev、nosuid、noexec。底层位于 /var/lib/mama-stage-volumes。SQLite 逻辑上限 180 MB，图片逻辑上限 680 MB。应用 CPU 上限为单核的 35%，内存硬上限 320 MiB，最多 32 个任务。与其他业务共享宿主内核和物理磁盘，未作负载测试。
- 独立的 mama-stage.service 和 mama-stage.socket 没有开机自启。主机重启后按需启动两个单元，服务自动拉起两个挂载。不要改动全机网络、默认 Python、Caddy 或其他应用服务。检查部署报告时 HSTS 子域和预加载仍为 W005、W021，未对该域名作整域承诺。

## 管理操作

在已获授权的新加坡主机 SSH 会话中执行。状态与只读检查如下。

```sh
systemctl is-active mama-stage.socket mama-stage.service
sudo df -h /var/lib/mamastage/db /var/lib/mamastage/media
cat /srv/mama-stage/REVISION
curl --fail --unix-socket /run/mama-stage.sock -H 'X-Forwarded-Proto: https' -o /dev/null -w '%{http_code}\n' http://mamasrecipe.fans/start/
```

仅在计划停用时执行 `sudo systemctl stop mama-stage.socket mama-stage.service`，保留数据。需要重新启用时执行 `sudo systemctl start mama-stage.socket mama-stage.service`。不要用生产数据库或真实照片初始化。

## 从内部测试到三网验收

SSH 转发、测试证书和模拟代理头只验证应用。当前已开放受限真机测试，保持公开注册关闭。按[大陆直连验收](mainland.md)对最终版本逐项实测。通过前不得以隔离环境替代公开服务。

## 首次内部验证

- SSH 经本机临时 TLS 转发到远端套接字，Host 为 mamasrecipe.fans，未安装系统信任证书。首页、注册、导入入口、静态 CSS 和分享图返回 200，错误 Host 返回 400。非授权系统用户无套接字写权限。
- Chromium 手机视口首轮选图后预览未出现，不能排除延迟加载脚本导致的时序问题。第二轮等待页面完成加载并放宽测试超时后，注册、样本文档导入、图片预留及上传两次 200、私藏访客 404、配方和照片分别公开、分享图、复制链接回读、配方撤回后配方页与配图 404 均通过。真机仍需专测页面未完全加载时选图。未测微信实际转发、公网证书及三网链路。
- 已清理两名测试用户和对应测试资料。用户、家庭、书、记忆、照片及会话计数均为零，媒体卷无残留文件，SQLite quick_check 正常。清理后首页 200，原有代理及两个业务服务进程号和重启计数未变，未发现失败单元。
