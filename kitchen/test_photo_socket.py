import io
import socket
import tempfile
from concurrent.futures import ThreadPoolExecutor
from unittest.mock import Mock, patch

from botocore.exceptions import BotoCoreError, ClientError
from django.test import SimpleTestCase

from . import media, photo_socket


class PrivatePhotoSocket(SimpleTestCase):
    key = media.path("ab" * 16, "thumb")

    def test_reject_out_of_scope_requests_before_storage(self):
        storage = Mock()
        for request in (
            f"GET other {self.key} 0",
            f"DELETE fixed {self.key} 0",
            f"GET fixed {self.key.replace('photos/', 'incoming/')} 0",
            f"GET fixed {self.key.replace('/ab/', '/cd/')} 0",
            f"GET fixed {self.key}/../other.jpg 0",
            f"PUT fixed {self.key} 100001",
            f"PUT fixed {self.key} 10",
        ):
            with self.subTest(request=request), self.assertRaises(ValueError):
                photo_socket.transfer(io.BytesIO((request + "\n").encode()), storage, "fixed")
        self.assertFalse(storage.mock_calls)

    def test_round_trip_and_unavailable_socket(self):
        storage = Mock()
        storage.get_object.side_effect = [
            dict(Body=io.BytesIO(b"test"), ContentType="image/jpeg", ContentLength=4),
            ClientError({"Error": {"Code": "NoSuchKey"}}, "GetObject"),
        ]
        with tempfile.TemporaryDirectory(dir="/tmp") as root:
            path = root + "/photo.sock"
            with self.settings(PHOTO_SOCKET=path), patch("kitchen.media.client") as direct:
                client = media.s3()
                direct.assert_not_called()
            with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as listener:
                listener.bind(path)
                listener.listen()
                listener.settimeout(2)

                def serve():
                    for _ in range(3):
                        conn, _ = listener.accept()
                        photo_socket.handle(conn, storage, "fixed")

                with ThreadPoolExecutor(1) as pool:
                    task = pool.submit(serve)
                    args = dict(Bucket="fixed", Key=self.key)
                    put = dict(
                        **args,
                        Body=b"test",
                        ContentType="image/jpeg",
                        CacheControl="private, no-store",
                    )
                    client.put_object(**put)
                    storage.put_object.assert_called_once_with(**put)
                    obj = client.get_object(**args)
                    self.assertEqual(obj["Body"].read(), b"test")
                    with self.assertRaises(ClientError) as missing:
                        client.get_object(**args)
                    self.assertEqual(missing.exception.response["Error"]["Code"], "NoSuchKey")
                    task.result()
            with self.assertRaises(BotoCoreError):
                client.get_object(**args)
