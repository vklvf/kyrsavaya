import io
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from app import app, LIMIT, SIGNATURES


class UploadTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.folder = Path(directory.name)
        self.settings = patch.dict(app.config, UPLOAD_DIR=self.folder, TESTING=True)
        self.settings.start()
        self.addCleanup(self.settings.stop)
        self.client = app.test_client()

    def send(self, content, name):
        response = self.client.post("/api/uploads", data={"file": (io.BytesIO(content), name)})
        self.addCleanup(response.request.input_stream.close)
        self.addCleanup(response.close)
        return response

    def test_formats(self):
        for ext, header in SIGNATURES.items():
            data = header + b"sample"
            response = self.send(data, "test" + ext.upper())
            self.assertEqual(response.status_code, 201)
            self.assertEqual((self.folder / (response.json["id"] + ext)).read_bytes(), data)

    def test_boundaries(self):
        for size, expected in [(LIMIT-1, 201), (LIMIT, 201), (LIMIT+1, 413)]:
            data = b"%PDF-" + bytes(size-5)
            self.assertEqual(self.send(data, "test.pdf").status_code, expected)
        self.assertEqual(len(list(self.folder.iterdir())), 2)

    def test_empty(self):
        self.assertEqual(self.send(b"", "a.pdf").status_code, 400)
        self.assertEqual(self.client.post("/api/uploads").status_code, 400)

    def test_types(self):
        self.assertEqual(self.send(b"test", "a.txt").status_code, 415)
        self.assertEqual(self.send(b"test", "a.png").status_code, 415)
        self.assertFalse(list(self.folder.iterdir()))

    def test_same_name(self):
        for i in range(2):
            self.assertEqual(self.send(b"%PDF-" + bytes([i]), "a.pdf").status_code, 201)
        self.assertEqual(len(list(self.folder.iterdir())), 2)

    def test_storage_failure(self):
        with patch("app.os.replace", side_effect=OSError):
            self.assertEqual(self.send(b"%PDF-1", "a.pdf").status_code, 500)
        self.assertFalse(list(self.folder.iterdir()))

    def test_multiple(self):
        files = [(io.BytesIO(b"%PDF-"), "x.pdf") for _ in range(2)]
        self.assertEqual(self.client.post("/api/uploads", data={"file": files}).status_code, 400)
