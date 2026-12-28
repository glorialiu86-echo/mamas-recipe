from email import policy
from email.parser import BytesParser
from unittest import TestCase

from .relay import registration_message


class RegistrationEmail(TestCase):
    def test_embedded_header_and_selectable_code(self):
        msg = registration_message("verify@example.org", "reader@example.org", "001234")
        parsed = BytesParser(policy=policy.default).parsebytes(msg.as_bytes())
        self.assertIn("001234", parsed.get_body(("plain",)).get_content())
        html = parsed.get_body(("html",)).get_content()
        self.assertIn(">001234</td>", html)
        self.assertNotIn("{{", html)
        self.assertNotIn("https://", html)
        picture = next(p for p in parsed.walk() if p.get_content_type() == "image/png")
        self.assertEqual(picture.get_content_disposition(), "inline")
        self.assertIn("cid:" + picture["Content-ID"][1:-1], html)
        self.assertTrue(picture.get_payload(decode=True).startswith(b"\x89PNG"))

    def test_reject_non_code(self):
        with self.assertRaises(ValueError):
            registration_message("verify@example.org", "reader@example.org", "<html>")


class RecipeRelay(TestCase):
    def test_recipe_text_stays_in_body(self):
        from .relay import recipe_message

        text = "椒盐花卷\nBcc: nobody@example.org\n<img src='https://example.org'>\n" + "卷" * 2048
        msg = recipe_message("verify@example.org", "reader@example.org", text)
        parsed = BytesParser(policy=policy.default).parsebytes(msg.as_bytes())
        self.assertEqual(parsed.get_content_type(), "text/plain")
        self.assertEqual(parsed.get_content().rstrip(), text)
        self.assertNotIn("Bcc", parsed)
        self.assertEqual(parsed["Subject"], "Mama’s Recipe")
        self.assertEqual(parsed["To"], "reader@example.org")
        for bad in ("", " ", 4, None, "a\x00b"):
            with self.assertRaises(ValueError):
                recipe_message("verify@example.org", "reader@example.org", bad)

    def test_accepted_socket_and_quota_without_external_delivery(self):
        import io
        import json
        import os
        import sqlite3
        from contextlib import closing, redirect_stderr
        from pathlib import Path
        from tempfile import TemporaryDirectory
        from unittest.mock import Mock, patch

        from . import relay

        def run(payload):
            conn = Mock()
            conn.makefile.return_value = io.BytesIO(payload)
            relay.handle(conn)
            return conn.sendall.call_args.args[0]

        sender = "verify@example.org"
        reader = "reader@example.org"
        text = "配方\n" + "花卷" * 800
        payload = json.dumps(dict(email=reader, recipe=text), ensure_ascii=False).encode() + b"\n"
        with (
            TemporaryDirectory() as root,
            patch.dict(
                os.environ,
                STATE_DIRECTORY=root,
                SMTP_FROM=sender,
                SMTP_HOST="smtp.invalid",
                SMTP_PORT="465",
                SMTP_USER="test",
                SMTP_PASSWORD="test",
            ),
            patch.object(relay.smtplib, "SMTP_SSL") as smtp,
            patch.object(relay.smtplib, "SMTP") as starttls,
            redirect_stderr(io.StringIO()) as diagnostics,
        ):
            smtp.return_value.send_message.return_value = {}
            self.assertEqual(run(payload), b"OK\n")
            send = smtp.return_value.send_message
            self.assertEqual(send.call_args.kwargs, dict(from_addr=sender, to_addrs=[reader]))
            self.assertEqual(send.call_args.args[0].get_content().strip(), text)
            code = json.dumps(dict(email=reader, code="001234")).encode() + b"\n"
            self.assertEqual(run(code), b"OK\n")
            self.assertIn("001234", send.call_args.args[0].get_body(("plain",)).get_content())
            body = b"PK\x03\x04" + b"z" * relay.MAX_REQUEST
            header = json.dumps(dict(email=reader, archive_bytes=len(body))).encode() + b"\n"
            self.assertEqual(run(header + body), b"OK\n")
            (attachment,) = send.call_args.args[0].iter_attachments()
            self.assertEqual(attachment.get_content_type(), "application/zip")
            self.assertEqual(attachment.get_payload(decode=True), body)
            send.return_value = {reader: (550, b"refused")}
            self.assertEqual(run(header + body), b"ERR\n")
            for bad in (
                header + body[:-1],
                header + b"x" * len(body),
                b'{"email":"a@example.org","archive_bytes":99999999}\n',
                payload.rstrip(),
                b" " * relay.MAX_REQUEST + payload,
                b" " * 2048 + code,
                b'{"email":"a@example.org","recipe":"a","code":"000001"}\n',
                b'{"email":"a@example.org,b@example.org","recipe":"a"}\n',
                b'{"email":"a@example.org","recipe":"a","subject":"bad"}\n',
            ):
                self.assertEqual(run(bad), b"ERR\n")
            with closing(sqlite3.connect(Path(root) / "quota.sqlite3")) as db, db:
                self.assertEqual(db.execute("SELECT attempts FROM quota").fetchone(), (4,))
                db.execute("UPDATE quota SET attempts=50")
            self.assertEqual(run(payload), b"ERR\n")
            self.assertEqual(smtp.call_count, 4)
            starttls.assert_not_called()
            self.assertNotIn(reader, diagnostics.getvalue())
            self.assertNotIn("花卷", diagnostics.getvalue())
