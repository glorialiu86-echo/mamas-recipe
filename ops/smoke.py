"""Exercise production settings and restore on an isolated loopback instance."""

import os
import secrets
import socket
import subprocess
import sys
import tempfile
import time
from http.client import HTTPConnection
from pathlib import Path

from snapshot import snapshot


def run():
    with tempfile.TemporaryDirectory() as d:
        database = Path(d) / "family.sqlite3"
        restored = Path(d) / "restored.sqlite3"
        env = {
            **os.environ,
            "LOCAL_DEV": "0",
            "SECRET_KEY": secrets.token_urlsafe(64),
            "HOSTS": "localhost",
            "DATABASE": str(database),
            "STATIC_ROOT": str(Path(d) / "static"),
        }

        def manage(*args):
            subprocess.run([sys.executable, "manage.py", *args], check=True, env=env)

        manage("collectstatic", "--noinput", "-v", "0")
        manage("migrate", "--noinput", "-v", "0")
        # HSTS authority stops at this hostname. Preload needs domain owner review.
        manage("check", "--deploy")
        manage(
            "shell",
            "-v",
            "0",
            "-c",
            "from django.core.checks import run_checks; unexpected=[str(c) for c in run_checks(include_deployment_checks=True) if c.id not in {'security.W005','security.W021'}]; assert not unexpected,unexpected",
        )
        manage(
            "shell",
            "-v",
            "0",
            "-c",
            "from django.contrib.auth.models import User; User.objects.create(username='restore-check')",
        )
        snapshot(database, restored)
        env["DATABASE"] = str(restored)
        manage(
            "shell",
            "-v",
            "0",
            "-c",
            "from django.contrib.auth.models import User; assert User.objects.filter(username='restore-check').exists()",
        )
        with socket.socket() as sock:
            sock.bind(("127.0.0.1", 0))
            port = sock.getsockname()[1]
        server = subprocess.Popen(
            [
                sys.executable,
                "-m",
                "gunicorn",
                "--no-control-socket",
                "--workers",
                "1",
                "--threads",
                "4",
                "--bind",
                f"127.0.0.1:{port}",
                "album.wsgi:application",
            ],
            env=env,
        )

        def check(path, expected, https=True):
            conn = HTTPConnection("127.0.0.1", port, timeout=5)
            conn.request(
                "GET",
                path,
                headers={"Host": "localhost", "X-Forwarded-Proto": "https" if https else "http"},
            )
            response = conn.getresponse()
            body = response.read()
            assert response.status == expected, (path, response.status)
            if https:
                assert body
                assert response.getheader("Strict-Transport-Security")
            conn.close()

        try:
            for _ in range(100):
                try:
                    check("/", 301, False)
                    break
                except ConnectionRefusedError:
                    time.sleep(0.05)
            else:
                raise TimeoutError("server did not start")
            for path in [
                "/",
                "/start/",
                "/spring/",
                "/static/postcard.js",
                "/static/lantern.svg",
                "/static/globe.svg",
                "/static/share.jpg",
                "/signup/",
                "/login/",
                "/about/",
                "/schema.json",
                "/static/album.css",
                "/static/album.js",
                "/static/kitchen.svg",
                "/static/SKILL.md",
            ]:
                check(path, 200)
            print("Production smoke and restore passed")
        finally:
            server.terminate()
            server.wait(timeout=10)


if __name__ == "__main__":
    run()
