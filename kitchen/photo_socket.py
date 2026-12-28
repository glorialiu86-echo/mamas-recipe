"""One bounded GET or PUT per connection on a systemd-owned Unix socket."""

import io
import os
import re
import socket
from concurrent.futures import ThreadPoolExecutor
from functools import lru_cache
from threading import Semaphore
from urllib.parse import urlsplit

from botocore.exceptions import BotoCoreError, ClientError

LIMITS = {
    "base": (1440, 600000),
    "thumb": (480, 100000),
    "warm": (1440, 600000),
    "mask": (192, 24000),
}


@lru_cache(maxsize=4)
def client(endpoint, region, style, access, secret):
    import boto3
    from botocore.config import Config

    if not access or not secret:
        raise ValueError("Dedicated photo credentials required")
    u = urlsplit(endpoint)
    if u.scheme != "https" and u.hostname not in ("127.0.0.1", "localhost"):
        raise ValueError("PHOTO_ENDPOINT must use HTTPS")
    return boto3.client(
        "s3",
        endpoint_url=endpoint,
        aws_access_key_id=access,
        aws_secret_access_key=secret,
        region_name=region,
        config=Config(
            signature_version="s3v4",
            s3={"addressing_style": style},
            request_checksum_calculation="when_required",
            connect_timeout=4,
            read_timeout=12,
            retries={"total_max_attempts": 2},
        ),
    )


KEY = re.compile(r"photos/([0-9a-f]{2})/([0-9a-f]{32})/(base|warm|thumb|mask)\.jpg")


class PhotoSocket:
    def __init__(self, path):
        self.path = path

    def _request(self, method, bucket, key, body=b""):
        try:
            with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as conn:
                conn.settimeout(36)
                conn.connect(self.path)
                conn.sendall(f"{method} {bucket} {key} {len(body)}\n".encode("ascii"))
                if body:
                    conn.sendall(body)
                with conn.makefile("rb") as stream:
                    header = stream.readline(32)
                    if header == b"404\n":
                        raise ClientError({"Error": {"Code": "NoSuchKey"}}, "GetObject")
                    if method == "PUT" and header == b"200 0\n":
                        return {}
                    if method == "GET" and re.fullmatch(rb"200 [0-9]+\n", header):
                        size = int(header[4:])
                        if 0 < size <= max(cap for _, cap in LIMITS.values()):
                            data = stream.read(size)
                            if len(data) == size:
                                return dict(
                                    Body=io.BytesIO(data),
                                    ContentLength=size,
                                    ContentType="image/jpeg",
                                )
        except OSError:
            pass
        raise BotoCoreError()

    def get_object(self, *, Bucket, Key):
        return self._request("GET", Bucket, Key)

    def put_object(self, *, Bucket, Key, Body, ContentType, CacheControl):
        if ContentType != "image/jpeg" or CacheControl != "private, no-store":
            raise ValueError
        return self._request("PUT", Bucket, Key, Body)


def transfer(stream, storage, bucket):
    header = stream.readline(192)
    if not header.endswith(b"\n"):
        raise ValueError
    method, target, key, length = header[:-1].decode("ascii").split(" ")
    match = KEY.fullmatch(key)
    if target != bucket or not match or match[1] != match[2][:2]:
        raise ValueError
    cap = LIMITS[match[3]][1]
    if method == "GET" and length == "0":
        obj = storage.get_object(Bucket=bucket, Key=key)
        with obj["Body"] as body:
            size = obj["ContentLength"]
            if obj["ContentType"] != "image/jpeg" or not 0 < size <= cap:
                raise ValueError
            data = body.read(size + 1)
            if len(data) != size:
                raise ValueError
            return data
    if method != "PUT" or not length.isdecimal() or not 0 < int(length) <= cap:
        raise ValueError
    data = stream.read(int(length))
    if len(data) != int(length):
        raise ValueError
    storage.put_object(
        Bucket=bucket,
        Key=key,
        Body=data,
        ContentType="image/jpeg",
        CacheControl="private, no-store",
    )
    return b""


def handle(conn, storage, bucket):
    with conn:
        conn.settimeout(5)
        try:
            with conn.makefile("rb") as stream:
                data = transfer(stream, storage, bucket)
            reply = f"200 {len(data)}\n".encode("ascii") + data
        except ClientError as exc:
            missing = exc.response.get("Error", {}).get("Code") in ("404", "NoSuchKey")
            reply = b"404\n" if missing else b"502\n"
        except (ValueError, OSError, BotoCoreError):
            reply = b"502\n"
        try:
            conn.sendall(reply)
        except OSError:
            pass


def main():
    if os.getenv("LISTEN_PID") != str(os.getpid()) or os.getenv("LISTEN_FDS") != "1":
        raise RuntimeError("Expected one systemd socket")
    bucket = os.environ["PHOTO_BUCKET"]
    storage = client(
        os.environ["PHOTO_ENDPOINT"],
        os.getenv("PHOTO_REGION", "auto"),
        os.getenv("PHOTO_STYLE", "path"),
        os.environ["PHOTO_ACCESS_KEY"],
        os.environ["PHOTO_SECRET_KEY"],
    )
    with socket.socket(fileno=3) as listener, ThreadPoolExecutor(max_workers=3) as pool:
        if listener.family != socket.AF_UNIX or not bucket:
            raise RuntimeError("Expected a Unix socket and a fixed photo bucket")
        capacity = Semaphore(3)
        while True:
            capacity.acquire()
            conn, _ = listener.accept()
            task = pool.submit(handle, conn, storage, bucket)
            task.add_done_callback(lambda _: capacity.release())


if __name__ == "__main__":
    main()
