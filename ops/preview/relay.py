"""One systemd-accepted Unix stream, one code or recipe, no request logging."""

import json
import os
import re
import smtplib
import socket
import sqlite3
import ssl
import sys
from contextlib import closing
from datetime import datetime, timedelta, timezone
from email.message import EmailMessage
from email.utils import formatdate, make_msgid
from pathlib import Path

MAX_ARCHIVE = 6 * 1024 * 1024
MAX_REQUEST = 1024 * 1024
ATOM = r"[a-zA-Z0-9!#$%&'*+/=?^_`{|}~-]+"
LABEL = r"[a-zA-Z0-9](?:[a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?"


def mailbox(address):
    local, domain = address.split("@")
    domain = domain.encode("idna").decode("ascii")
    if (
        len(local) > 64
        or len(local) + 1 + len(domain) > 254
        or not re.fullmatch(rf"{ATOM}(?:\.{ATOM})*", local)
        or not re.fullmatch(rf"{LABEL}(?:\.{LABEL})+", domain)
    ):
        raise ValueError
    return f"{local}@{domain}"


def reserve_delivery():
    """Count attempts before SMTP, including ambiguous delivery after timeout."""
    path = Path(os.environ["STATE_DIRECTORY"]) / "quota.sqlite3"
    with closing(sqlite3.connect(path, timeout=2)) as db, db:
        db.execute("BEGIN IMMEDIATE")
        today = datetime.now(timezone(timedelta(hours=8))).date().isoformat()
        db.execute("CREATE TABLE IF NOT EXISTS quota (day TEXT PRIMARY KEY, attempts INTEGER)")
        result = db.execute(
            "INSERT INTO quota VALUES (?, 1) ON CONFLICT(day) DO UPDATE "
            "SET attempts = attempts + 1 WHERE attempts < 50",
            (today,),
        )
        if result.rowcount != 1:
            raise ValueError


def registration_message(sender, recipient, code):
    if not re.fullmatch("[0-9]{6}", code):
        raise ValueError
    assets = Path(__file__).resolve().parent
    message = EmailMessage()
    message["From"] = f"Mama’s Recipe <{sender}>"
    message["To"] = recipient
    message["Subject"] = "注册验证码 · Mama’s Recipe sign-up code"
    message["Date"] = formatdate()
    message["Message-ID"] = make_msgid(domain=sender.split("@")[1])
    message.set_content(
        f"你的 Mama’s Recipe 注册验证码是 {code}，10 分钟内有效。请勿转发。如果你没有申请注册，请忽略此邮件。\n\n"
        f"Your Mama’s Recipe registration code is {code}. It expires in 10 minutes. Do not share it. "
        "If you did not request this code, ignore this email.",
        cte="base64",
    )
    header = make_msgid(domain=sender.split("@")[1])
    html = (assets / "mail_code.html").read_text(encoding="utf-8")
    message.add_alternative(
        html.replace("{{code}}", code).replace("{{header}}", header[1:-1]),
        subtype="html",
        cte="base64",
    )
    message.get_payload()[-1].add_related(
        (assets / "mail_header.png").read_bytes(),
        maintype="image",
        subtype="png",
        cid=header,
        disposition="inline",
    )
    return message


def recipe_message(sender, recipient, recipe):
    if not isinstance(recipe, str) or not recipe.strip() or "\x00" in recipe:
        raise ValueError
    message = EmailMessage()
    message["From"] = f"Mama’s Recipe <{sender}>"
    message["To"] = recipient
    message["Subject"] = "Mama’s Recipe"
    message["Date"] = formatdate()
    message["Message-ID"] = make_msgid(domain=sender.split("@")[1])
    message.set_content(recipe, cte="base64")
    return message


def deliver(recipient, code=None, *, recipe=None, archive=None):
    sender = mailbox(os.environ["SMTP_FROM"])
    message = (
        registration_message(sender, recipient, code)
        if code is not None
        else recipe_message(sender, recipient, recipe)
    )
    if archive is not None:
        message.add_attachment(
            archive, maintype="application", subtype="zip", filename="mamas-recipe.zip"
        )
    host, port = os.environ["SMTP_HOST"], int(os.environ["SMTP_PORT"])
    reserve_delivery()
    context = ssl.create_default_context()
    if port == 465:
        client = smtplib.SMTP_SSL(host, port, timeout=4, context=context)
    else:
        client = smtplib.SMTP(host, port, timeout=4)
    try:
        if port != 465:
            client.starttls(context=context)
        client.login(os.environ["SMTP_USER"], os.environ["SMTP_PASSWORD"])
        if archive is not None:
            client.sock.settimeout(12)
        refused = client.send_message(message, from_addr=sender, to_addrs=[recipient])
        if refused:
            raise smtplib.SMTPRecipientsRefused(refused)
    finally:
        client.close()


def handle(conn):
    conn.settimeout(2)
    try:
        archive = None
        with conn.makefile("rb") as stream:
            line = stream.readline(MAX_REQUEST + 1)
            if len(line) > MAX_REQUEST or not line.endswith(b"\n"):
                raise ValueError
            request = json.loads(line.decode("utf-8"))
            if not isinstance(request, dict):
                raise ValueError
            if request.keys() == {"email", "archive_bytes"} and len(line) <= 2048:
                size = request["archive_bytes"]
                if type(size) is not int or not 0 < size <= MAX_ARCHIVE:
                    raise ValueError
                archive = stream.read(size)
                if len(archive) != size or not archive.startswith(b"PK\x03\x04"):
                    raise ValueError
        if archive is not None:
            deliver(
                mailbox(request["email"]),
                recipe="这道菜的存档含私藏资料，请妥善保管。解压后打开 index.html。\n\n"
                "Keep this private recipe archive safe. Unzip it and open index.html.",
                archive=archive,
            )
        elif request.keys() == {"email", "code"} and len(line) <= 2048:
            if not re.fullmatch("[0-9]{6}", request["code"]):
                raise ValueError
            deliver(mailbox(request["email"]), request["code"])
        elif request.keys() == {"email", "recipe"}:
            deliver(mailbox(request["email"]), recipe=request["recipe"])
        else:
            raise ValueError
    except Exception as error:
        status = getattr(error, "smtp_code", None)
        if isinstance(error, smtplib.SMTPRecipientsRefused):
            status = next(iter(error.recipients.values()))[0]
        print(type(error).__name__, status if isinstance(status, int) else "-", file=sys.stderr)
        # SMTP errors may include credentials, addresses or message content.
        reply = b"ERR\n"
    else:
        reply = b"OK\n"
    try:
        conn.sendall(reply)
    except OSError:
        pass


if __name__ == "__main__":
    with socket.socket(fileno=0) as connection:
        handle(connection)
