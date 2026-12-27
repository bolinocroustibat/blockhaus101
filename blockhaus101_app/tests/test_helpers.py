"""Unit tests for small helpers that do not call external services."""

import base64
import binascii
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from django.test import SimpleTestCase

from blockhaus101_app.helpers import save_b64_img


class TestSaveB64Img(SimpleTestCase):
    def test_writes_decoded_bytes(self) -> None:
        payload = base64.b64encode(b"image-bytes").decode()

        with TemporaryDirectory() as tmp, patch("blockhaus101_app.helpers.img.MEDIA_ROOT", tmp):
            path = save_b64_img(payload, "sample", "png")
            self.assertEqual(path, Path(tmp) / "sample.png")
            self.assertEqual(path.read_bytes(), b"image-bytes")

    def test_rejects_invalid_base64(self) -> None:
        with TemporaryDirectory() as tmp, patch("blockhaus101_app.helpers.img.MEDIA_ROOT", tmp):
            self.assertRaises(binascii.Error, save_b64_img, "not-base64", "sample")
