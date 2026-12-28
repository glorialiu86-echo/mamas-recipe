# 注册验证码和菜谱邮件服务

Django 保持现有的网络隔离。只有运行身份为 `mama-stage` 的普通进程能连接权限为 0600 的 `/run/mama-mail.sock`。SMTP 凭据只供独立的动态用户服务使用。每个连接只处理一个请求，以 UTF-8 JSON 行开头。注册验证码请求含换行最多 2048 字节。

```json
{"email":"reader@example.org","code":"001234"}
```

收件地址接受单个普通邮箱地址，域名支持 IDNA，本地部分为 ASCII 点分格式。验证码是六位 ASCII 数字字符串。主题和中英双语正文固定。客户端等待 12 秒，只将 `OK\n` 视作 SMTP 接受。此响应不能保证最终送达。超时、断连或 `ERR\n` 均不得创建账户或自动重试。验证码有效期、验证次数、单个邮箱与来源的频率限制由 Django 处理。

## 单道菜谱

```json
{"email":"reader@example.org","recipe":"葱油面\n\n食材\n• 面条 100 g\n\n做法\n1. 煮面。"}
```

带换行的完整请求最多 1 MiB。菜谱用 UTF-8 纯文本正文发送，主题固定为 Mama’s Recipe。注册验证码与菜谱共用套接字、投递响应和全站每日上限。Django 只允许登录用户将自己可读的指定版本发往自己的注册邮箱。收件人与正文均由服务器构建。每账户间隔至少一分钟、每小时最多 5 次，每来源每小时最多 10 次。不发送家庭记忆、私信、照片或附件。不要因超时重发。

## 删除前的单道菜谱存档

首行形如 `{"email":"reader@example.org","archive_bytes":12345}`，含换行最多 2048 字节。随后是指定长度的 ZIP 原始字节，最多 6 MiB。Django 只允许本人发送自己的菜谱到注册邮箱，包含该菜的全部版本、家庭记忆及照片。按上述相同频率独立限流，计入全站每日上限。客户端最多等待中继响应 22 秒。超限、打包失败或没有收到 `OK\n` 时保留菜谱，支持直接下载。

首次升级 ZIP 功能时，同步更新 `mama-mail@.service` 并执行 `systemctl daemon-reload`。在同一文件系统内原子替换 `/usr/local/lib/mama-mail/relay.py`，保留原文件备份。每个新连接启动的新进程会加载更新。用 `python -m unittest ops.preview.test_email` 在隔离环境模拟 SMTP 核验三种请求，不使用生产凭据。

## 配置

服务器需要 systemd、系统 Python 3.10 以上及其 sqlite3、SSL 模块、可信根证书和已有的 `mama-stage` 用户。使用 root 权限将以下配置写入 `/etc/mama-mail.env`，属主 root，权限 0600。凭据只在主机上填写，不放进仓库、命令行、Django 环境或日志。

```ini
SMTP_HOST=smtpdm.aliyun.com
SMTP_PORT=465
SMTP_USER=verify@example.org
SMTP_PASSWORD='REPLACE_WITH_SMTP_PASSWORD'
SMTP_FROM=verify@example.org
```

上例采用阿里云 DirectMail 华东 1（杭州）端点。按[发信区域选择地址](https://help.aliyun.com/zh/direct-mail/smtp-endpoints)，使用[设置好的发信地址和 SMTP 密码](https://help.aliyun.com/zh/direct-mail/user-guide/send-emails-using-smtp)，认证用户与发件地址一致。465 使用隐式 TLS，其他端口强制 STARTTLS，包括阿里云的 80 和 25 以及普通 SMTP 的 587。均校验证书和主机名。

## 安装与检查

配置完成后，从 `ops/preview` 目录以 root 执行。

```sh
install -d -o root -g root -m 0755 /usr/local/lib/mama-mail
install -o root -g root -m 0644 relay.py mail_code.html mail_header.png /usr/local/lib/mama-mail/
install -o root -g root -m 0644 mama-mail.socket mama-mail@.service /etc/systemd/system/
systemd-analyze verify /etc/systemd/system/mama-mail.socket /etc/systemd/system/mama-mail@.service
systemctl daemon-reload
systemctl enable --now mama-mail.socket
stat -c '%U %a' /run/mama-mail.sock
```

应显示 `mama-stage 600`。以下检查使用无效请求，不连接外部 SMTP，也不消耗额度。

```sh
runuser -u mama-stage -- /usr/bin/python3 - <<'PY'
import socket
with socket.socket(socket.AF_UNIX) as conn:
    conn.settimeout(12)
    conn.connect('/run/mama-mail.sock')
    conn.sendall(b'{}\n')
    assert conn.recv(32) == b'ERR\n'
PY
```

每个连接启动一个独立进程，最多并行 4 个，单次运行上限 20 秒。凭据变更在下次连接时生效。停用时执行 `systemctl disable --now mama-mail.socket`，已接收的请求可能仍会完成。

## 全站上限

按北京时间自然日最多尝试发送 50 封。合法请求在连接 SMTP 前用 SQLite 写事务占用一个名额，失败或超时也占用，避免投递状态不明时超额。达到上限或计数器不可用时拒发。systemd 的 `StateDirectory=mama-mail` 将日期和计数保存在 `/var/lib/mama-mail/quota.sqlite3`，重启后保留。此上限适用于本机此服务的全部进程。不要在升级或重启时清除该目录。服务不记录邮箱、验证码、邮件内容或 SMTP 诊断原文。
