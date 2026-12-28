"""Exercise production settings and restore on an isolated inherited Unix socket."""

import hashlib
import os
import secrets
import socket
import subprocess
import sys
import tempfile
import time
from http.client import HTTPConnection
from pathlib import Path

from portable import restore, verify


def exercise_offsite(package, destination, snapshot_args=()):
    """Synthetic data only. Temporary test identities are never operator keys."""
    root = destination.parent
    key = root / "test.key"
    wrong = root / "wrong.key"
    recipients = root / "recipients"
    for path in (key, wrong):
        subprocess.run(["age-keygen", "-o", path], check=True, stderr=subprocess.DEVNULL)
    subprocess.run(["age-keygen", "-y", "-o", recipients, key], check=True)
    archive = root / "test.age"
    tool = [sys.executable, "ops/offsite.py"]

    def reject(output, *args):
        result = subprocess.run([*tool, *args], stderr=subprocess.PIPE)
        assert result.returncode and not output.exists()

    reject(archive, "seal", recipients, archive, sys.executable, "-c", "pass")
    reject(
        archive,
        "seal",
        recipients,
        archive,
        sys.executable,
        "-c",
        "import sys;sys.stdout.buffer.write(b'checksums'+bytes(503));sys.exit(1)",
    )
    subprocess.run([*tool, "seal", recipients, archive, *tool, "stream", package], check=True)
    payload = archive.read_bytes()
    assert archive.stat().st_mode & 0o077 == 0
    assert payload.startswith(b"age-encryption.org/v1") and b"TEST_DISH" not in payload
    reject(destination, "recover", wrong, archive, destination)
    cut = root / "partial.age"
    cut.write_bytes(payload[:-1])
    reject(destination, "recover", key, cut, destination)
    if snapshot_args:
        subprocess.run([*tool, "recover", key, archive, root / "archive-only"], check=True)
        reject(destination, "recover", key, archive, destination, *snapshot_args[:-1], "0" * 64)
    subprocess.run([*tool, "recover", key, archive, destination, *snapshot_args], check=True)
    for args in (
        ["seal", recipients, archive, *tool, "stream", package],
        ["recover", key, archive, destination],
    ):
        assert subprocess.run([*tool, *args], stderr=subprocess.PIPE).returncode
    assert archive.read_bytes() == payload
    print("Offsite transfer, interruption, wrong identity, truncation and overwrite checks passed")


def run(*, offsite=False):
    with tempfile.TemporaryDirectory() as d:
        database = Path(d) / "family.sqlite3"
        package = Path(d) / "backup"
        restored = Path(d) / "recovered"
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
from django.test import Client
from django.contrib.sessions.models import Session
from kitchen.models import Family,Book
from io import BytesIO
from PIL import Image
f=Family.objects.create(manager=User.objects.create(username='restore-check'),name='smoke')
data=BytesIO()
Image.new('RGB',(100,80),'brown').save(data,'JPEG')
obj=media.fallback(f,data.getvalue(),None)
book=Book.objects.create(family=f,public=True)
book.memories.create(kind='photo',portrait=obj)
book.memories.create(kind='story',text='TEST_PRIVATE_MEMORY')
data=BytesIO()
Image.new('RGB',(100,80),'orange').save(data,'JPEG')
book.memories.create(kind='photo',portrait=media.fallback(f,data.getvalue(),None), public=True)
book.memories.create(kind='interview',text='TEST_WITHDRAWN_STORY',public=True)
book.pages.create(number=1,approved=True,portrait=obj,doc=dict(title="TEST_DISH",pride="TEST_QUOTE",
    cook="TEST",country="CN",region="浙江",language="zh",ingredients=[],steps=["TEST"]))
media.reserve(f,{"base":100,"thumb":100})
retired=media.fallback(f,data.getvalue(),None)
retired.state="retired"
retired.save(update_fields=["state"])
Client(HTTP_HOST="localhost").force_login(f.manager)
assert Session.objects.count()==1
""",
        )
        subprocess.run(
            [sys.executable, "ops/portable.py", "export", str(package)], check=True, env=env
        )
        assert len(list(package.rglob("base.jpg"))) == 2
        part = next(package.rglob("thumb.jpg"))
        original = part.read_bytes()
        part.write_bytes(bytes(len(original)))
        try:
            restore(package, restored)
        except ValueError:
            assert not restored.exists()
        else:
            raise AssertionError("Corrupted backup accepted")
        part.write_bytes(original)
        # A bad source copied into a brand-new manifest must still disagree
        # with the upload digest in the database.
        photo = next(package.rglob("base.jpg"))
        body = photo.read_bytes()
        wrong = bytes(len(body))
        manifest = package / "checksums"
        trusted = manifest.read_text()
        photo.write_bytes(wrong)
        manifest.write_text(
            trusted.replace(hashlib.sha256(body).hexdigest(), hashlib.sha256(wrong).hexdigest())
        )
        try:
            verify(package)
        except ValueError as exc:
            assert "recorded upload" in str(exc)
        else:
            raise AssertionError("Changed source accepted")
        photo.write_bytes(body)
        manifest.write_text(trusted)
        # Do not follow media links into the original archive.
        part.rename(part.with_suffix(".saved"))
        part.symlink_to(part.with_suffix(".saved"))
        try:
            restore(package, restored)
        except ValueError:
            assert not restored.exists()
        else:
            raise AssertionError("Linked photo accepted")
        part.unlink()
        part.with_suffix(".saved").rename(part)
        (package / "photos" / "unexpected.jpg").write_bytes(b"TEST")
        subprocess.run(
            [sys.executable, "ops/portable.py", "restore", str(package), str(restored)],
            check=True,
            env=env,
        )
        assert not (restored / "media/photos/unexpected.jpg").exists()
        try:
            restore(package, restored)
        except FileExistsError:
            pass
        else:
            raise AssertionError("Existing recovery directory reused")
        # A newer export must not resurrect a deleted story or photo, or
        # restore an old publication grant for a retained private photo.
        manage(
            "shell",
            "-v",
            "0",
            "-c",
            """from django.test import Client
from django.test.utils import setup_test_environment
from kitchen.models import Family
setup_test_environment()
owner=Client(HTTP_HOST="localhost")
owner.force_login(Family.objects.get().manager)
assert owner.post("/memory/3/change/", {"action":"hide"}, secure=True).status_code==302
assert owner.post("/memory/4/change/", {"action":"hide"}, secure=True).status_code==302
for pk in (1,2):
    path=f"/memory/{pk}/change/"
    preview=owner.post(path,{"action":"check-delete"},secure=True)
    assert preview.status_code==200
    result=owner.post(path,{"action":"delete","token":preview.context["delete_token"]},secure=True)
    assert result.status_code==302
""",
        )
        fresh = Path(d) / "fresh"
        updated = Path(d) / "updated"
        subprocess.run(
            [sys.executable, "ops/portable.py", "export", str(fresh), "--reuse", str(package)],
            check=True,
            env=env,
        )
        assert len(list(fresh.rglob("base.jpg"))) == 1
        for image in fresh.rglob("*.jpg"):
            assert not image.samefile(package / image.relative_to(fresh))
        # Rehearse loss of the media store after deletions. Only the smaller
        # database snapshot and the original complete archive survived.
        restore(fresh, Path(d) / "fresh-check")
        latest = Path(d) / "latest.sqlite3"
        subprocess.run([sys.executable, "ops/snapshot.py", latest], check=True, env=env)
        expected = hashlib.sha256(latest.read_bytes()).hexdigest()
        manage(
            "shell",
            "-v",
            "0",
            "-c",
            """from kitchen.models import Family,Book
from kitchen import media
from io import BytesIO
from PIL import Image
data=BytesIO()
Image.new("RGB",(80,90),"blue").save(data,"JPEG")
photo=media.fallback(Family.objects.get(),data.getvalue(),None)
Book.objects.get().memories.create(kind="photo",portrait=photo)
""",
        )
        missing = Path(d) / "needs-another-photo.sqlite3"
        subprocess.run([sys.executable, "ops/snapshot.py", missing], check=True, env=env)
        args = ["--snapshot", latest, expected]
        tool = [sys.executable, "ops/portable.py", "restore"]
        before = package / "album.sqlite3"
        for source, db, digest, error in (
            (package, latest, "0" * 64, b"trusted inventory"),
            (
                fresh,
                before,
                hashlib.sha256(before.read_bytes()).hexdigest(),
                b"confirmation history",
            ),
            (
                package,
                missing,
                hashlib.sha256(missing.read_bytes()).hexdigest(),
                b"new or unverified photo",
            ),
        ):
            bad = subprocess.run(
                [*tool, source, updated, "--snapshot", db, digest], stderr=subprocess.PIPE
            )
            assert bad.returncode and error in bad.stderr and not updated.exists(), bad.stderr
        if offsite:
            exercise_offsite(package, updated, args)
        else:
            subprocess.run([*tool, package, updated, *args], check=True, env=env)
        assert hashlib.sha256(latest.read_bytes()).hexdigest() == expected
        assert len(list(updated.rglob("base.jpg"))) == 1
        assert sorted(path.relative_to(updated) for path in updated.rglob("*.jpg")) == sorted(
            path.relative_to(Path(d) / "fresh-check")
            for path in (Path(d) / "fresh-check").rglob("*.jpg")
        )
        verify(package)
        env["PHOTO_ROOT"] = str(updated / "media")
        env["DATABASE"] = str(updated / "db/album.sqlite3")
        manage(
            "shell",
            "-v",
            "0",
            "-c",
            """from django.test import Client
from kitchen.models import Family,Memory,Page,Portrait
from django.contrib.sessions.models import Session
assert not Session.objects.exists()
assert Memory.objects.count()==2 and Portrait.objects.count()==1
assert not Page.objects.get().portrait_id
visitor=Client(HTTP_HOST="localhost")
owner=Client(HTTP_HOST="localhost")
owner.force_login(Family.objects.get().manager)
for path in ("/memory/1/","/memory/1/image/","/memory/2/"):
    assert owner.get(path,secure=True).status_code==404
for path in ("/memory/4/","/memory/3/","/memory/3/image/","/memory/3/image/?thumb=1"):
    assert visitor.get(path,secure=True).status_code==404
    assert owner.get(path,secure=True).status_code==200
for path in ("/r/1/v/1/","/r/1/v/1/export/"):
    result=visitor.get(path,secure=True)
    assert result.status_code==200 and b"TEST_WITHDRAWN_STORY" not in result.content
assert b"TEST_WITHDRAWN_STORY" in owner.get("/memory/4/",secure=True).content
""",
        )
        env["PHOTO_ROOT"] = str(restored / "media")
        env["DATABASE"] = str(restored / "db/album.sqlite3")
        env["SECRET_KEY"] = secrets.token_urlsafe(64)
        manage(
            "shell",
            "-v",
            "0",
            "-c",
            """import hashlib
from django.contrib.sessions.models import Session
from django.test import Client
from kitchen.models import Family,Memory,Portrait
assert not Session.objects.exists()
assert Portrait.objects.count()==2 and not Portrait.objects.exclude(state="claimed").exists()
owner=Client(HTTP_HOST="localhost")
owner.force_login(Family.objects.get().manager)
item=Memory.objects.get(kind="photo",public=False)
photo=owner.get(item.get_absolute_url()+"image/",secure=True)
assert photo.status_code==200 and hashlib.sha256(photo.content).hexdigest()==item.portrait.checksum
assert owner.get(item.get_absolute_url()+"image/?thumb=1",secure=True).status_code==200
shared=Memory.objects.get(kind="photo",public=True)
visitor=Client(HTTP_HOST="localhost")
public=visitor.get(shared.get_absolute_url()+"image/",secure=True)
assert public.status_code==200 and hashlib.sha256(public.content).hexdigest()==shared.portrait.checksum
assert public.content!=photo.content
assert visitor.get(item.get_absolute_url()+"image/?thumb=1",secure=True).status_code==404
story=Memory.objects.get(kind="story")
assert b"TEST_PRIVATE_MEMORY" in owner.get(story.get_absolute_url(),secure=True).content
""",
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
                assert b"TEST_PRIVATE_MEMORY" not in body
            conn.close()
            return body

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
                "/interview.schema.json",
                "/recreation.schema.json",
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
                "/static/seg/matting.js",
                "/static/seg/ort.wasm.min.js",
                "/static/seg/ort-wasm-simd-threaded.mjs",
                "/static/seg/ort-wasm-simd-threaded.wasm",
                "/static/seg/modnet.onnx",
                "/static/photos.js",
                "/static/kitchen.svg",
                "/static/SKILL.md",
            ]:
                check(path, 200)
            assert b"TEST_DISH" in check("/r/1/v/1/", 200)
            assert b"TEST_QUOTE" in check("/r/1/v/1/export/", 200)
            check("/r/1/v/1/picture/", 404)
            check("/memory/1/image/", 404)
            check("/memory/2/", 404)
            assert b"TEST_WITHDRAWN_STORY" in check("/memory/4/", 200)
            memory = check("/memory/3/", 200)
            head = memory.split(b"</head>")[0]
            assert b'property="og:image" content="https://localhost/static/share.jpg"' in head
            assert b'property="og:url" content="https://localhost/memory/3/"' in head
            assert b"TEST_DISH" in head and b"/memory/3/image/" not in head
            assert b'href="/r/1/v/1/"' in memory
            assert check("/memory/3/image/", 200).startswith(b"\xff\xd8")
            # Running the recovered site must not mutate the backup.
            verify(package)
            print("Production smoke and restore passed")
        finally:
            server.terminate()
            server.wait(timeout=10)


if __name__ == "__main__":
    if sys.argv[1:] not in ([], ["--offsite"]):
        raise SystemExit("Usage: smoke.py [--offsite]")
    run(offsite=bool(sys.argv[1:]))
