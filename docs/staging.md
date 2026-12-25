# 新加坡隔离测试环境

2026-12-25 已在现有主机部署提交 `6ee9e5b` 的独立副本。只接收合成测试资料。未部署工作区中并行开发的变更。生产服务、现有网站入口、证书、DNS 和企业备案均保持原状。

## 访问边界

- 域名 `mamasrecipe.fans` 已个人实名，DNSPod 两个权威节点当时均无根域 A/AAAA 记录。当前只作 Django 允许的 Host。没有公网测试 URL，没有对手机开放。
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

SSH 转发、测试证书和模拟代理头只验证应用。若后续开放真机测试，需先准备独立域名解析、可信 TLS、受限邀请入口与撤销机制、管理路径隔离及测试数据清理机制，保持公开注册关闭。按[大陆直连验收](mainland.md)对最终版本逐项实测。通过前不得以隔离环境替代公开服务。

## 首次内部验证

- SSH 经本机临时 TLS 转发到远端套接字，Host 为 mamasrecipe.fans，未安装系统信任证书。首页、注册、导入入口、静态 CSS 和分享图返回 200，错误 Host 返回 400。非授权系统用户无套接字写权限。
- Chromium 手机视口首轮选图后预览未出现，不能排除延迟加载脚本导致的时序问题。第二轮等待页面完成加载并放宽测试超时后，注册、样本文档导入、图片预留及上传两次 200、私藏访客 404、配方和照片分别公开、分享图、复制链接回读、配方撤回后配方页与配图 404 均通过。真机仍需专测页面未完全加载时选图。未测微信实际转发、公网证书及三网链路。
- 已清理两名测试用户和对应测试资料。用户、家庭、书、记忆、照片及会话计数均为零，媒体卷无残留文件，SQLite quick_check 正常。清理后首页 200，原有代理及两个业务服务进程号和重启计数未变，未发现失败单元。
