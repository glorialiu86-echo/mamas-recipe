"""Exercise production settings and restore on an isolated inherited Unix socket."""

import os
import secrets
import socket
import subprocess
import sys
import tempfile
import time
from http.client import HTTPConnection
from pathlib import Path

from portable import verify


def run():
    with tempfile.TemporaryDirectory() as d:
        database = Path(d) / "family.sqlite3"
        package = Path(d) / "backup"
        restored = package / "album.sqlite3"
        env = {
            **os.environ,
            "PHOTO_BUCKET": "",
            "PHOTO_MIN_FREE": "0",
            "PHOTO_ROOT": str(Path(d) / "media"),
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
        manage("check_ingredients")
        manage("review_load", "--preflight")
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
            """from django.contrib.auth.models import User
from kitchen import media
from kitchen.models import Family,Book
from io import BytesIO
from PIL import Image
f=Family.objects.create(manager=User.objects.create(username='restore-check'),name='smoke')
data=BytesIO()
Image.new('RGB',(100,80),'brown').save(data,'JPEG')
obj=media.fallback(f,data.getvalue(),None)
Book.objects.create(family=f).memories.create(kind='photo',portrait=obj)
""",
        )
        subprocess.run(
            [sys.executable, "ops/portable.py", "export", str(package)], check=True, env=env
        )
        part = next(package.rglob("thumb.jpg"))
        original = part.read_bytes()
        part.write_bytes(bytes(len(original)))
        try:
            verify(package)
        except ValueError:
            pass
        else:
            raise AssertionError("Corrupted backup accepted")
        part.write_bytes(original)
        verify(package)
        env["PHOTO_ROOT"] = str(package)
        env["DATABASE"] = str(restored)
        manage(
            "shell",
            "-v",
            "0",
            "-c",
            "from kitchen.models import Memory; from kitchen import media; obj=Memory.objects.get(book__family__manager__username='restore-check').portrait; assert media.local().exists(media.path(obj.key,'thumb'))",
        )
        address = str(Path(d) / "web.sock")
        listener = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        listener.bind(address)
        listener.listen()
        env["SOCKET_FD"] = str(listener.fileno())
        server = subprocess.Popen(
            [
                sys.executable,
                "-c",
                """import os,sys
os.dup2(int(os.environ['SOCKET_FD']),3)
os.set_inheritable(3,True)
os.environ.update(LISTEN_PID=str(os.getpid()),LISTEN_FDS="1")
os.execv(sys.executable,[sys.executable,"-m","gunicorn",*sys.argv[1:]])""",
                "--no-control-socket",
                "--workers",
                "1",
                "--threads",
                "4",
                "album.wsgi:application",
            ],
            env=env,
            pass_fds=(listener.fileno(),),
        )
        listener.close()

        def check(path, expected, https=True):
            conn = HTTPConnection("localhost", timeout=5)
            conn.sock = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
            conn.sock.settimeout(5)
            conn.sock.connect(address)
            conn.request(
                "GET",
                path,
                headers={"Host": "localhost", "X-Forwarded-Proto": "https" if https else "http"},
            )
            response = conn.getresponse()
            body = response.read()
            assert response.status == expected, (path, response.status)
            if path.endswith((".onnx", ".wasm")):
                assert "max-age=604800" in response.getheader("Cache-Control", "")
            if path.endswith(".wasm"):
                assert response.getheader("Content-Type").startswith("application/wasm")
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
                "/static/posters.js",
                "/static/posters.css",
                "/static/tribute.css",
                "/static/lantern.svg",
                "/static/globe.svg",
                "/static/share.jpg",
                "/signup/",
                "/terms/",
                "/login/",
                "/about/",
                "/schema.json",
                "/static/album.css",
                "/static/masthead.svg",
                "/static/crew.png",
                "/static/kickers.svg",
                "/static/spark.svg",
                "/static/love.svg",
                "/static/theme.css",
                "/static/youjiang.png",
                "/static/album.js",
                "/static/cover.js",
                "/static/seg/worker.js",
                "/static/seg/ort.wasm.min.js",
                "/static/seg/ort-wasm-simd-threaded.mjs",
                "/static/seg/ort-wasm-simd-threaded.wasm",
                "/static/seg/person.onnx",
                "/static/photos.js",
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
