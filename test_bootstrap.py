"""Offline tests for the self-contained model and runtime installer."""
from hashlib import sha256
from io import BytesIO
from pathlib import Path
import tarfile
import tempfile
import unittest
from unittest.mock import patch
import zipfile

import bootstrap as b


def expected(data):
    return len(data), sha256(data).hexdigest()


class Response(BytesIO):
    def __init__(self, data, byte_range=None):
        super().__init__(data)
        self.status = 206 if byte_range else 200
        self.headers = {"Content-Range": byte_range}


class BootstrapTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.url = "https://example.invalid/model"
        self.file = self.root / "model.gguf"
        self.part = self.root / "model.gguf.part"
        self.status = []
        network = patch.object(b, "build_opener")
        self.request = network.start().return_value.open
        self.addCleanup(network.stop)
        timer = patch.object(b.time, "sleep")
        timer.start()
        self.addCleanup(timer.stop)

    def fetch(self):
        return b._download(self.url, self.file, expected(b"abcdef"), self.status.append)

    def test_disconnect_and_resume_then_offline_verification(self):
        self.request.side_effect = [Response(b"ab"), Response(b"cdef", "bytes 2-5/6")]
        self.assertEqual(self.fetch().read_bytes(), b"abcdef")
        self.assertEqual(self.request.call_args.args[0].get_header("Range"), "bytes=2-")
        self.assertFalse(self.part.exists())
        self.assertEqual(self.fetch(), self.file)
        self.assertEqual(self.request.call_count, 2)

    def test_full_response_replaces_partial_and_stale_partial_restarts(self):
        self.part.write_bytes(b"Xb")
        self.request.side_effect = [Response(b"cdef", "bytes 2-5/6"), Response(b"abcdef")]
        self.assertEqual(self.fetch().read_bytes(), b"abcdef")
        self.assertEqual(self.request.call_count, 2)
        self.file.unlink()
        self.part.write_bytes(b"ab")
        self.request.side_effect = [Response(b"abcdef")]
        self.assertEqual(self.fetch().read_bytes(), b"abcdef")

    def test_reject_wrong_range_hash_and_oversize(self):
        self.part.write_bytes(b"ab")
        self.request.side_effect = [Response(b"ef", "bytes 4-5/6"), Response(b"abcdefg"),
                                    Response(b"abcdef"[:-1] + b"x"), Response(b"abcdey")]
        for _ in range(3):
            with self.assertRaises(ValueError):
                self.fetch()
            self.assertFalse(self.file.exists())
        self.file.write_bytes(b"alien!")
        with self.assertRaises(ValueError):
            self.fetch()
        self.assertEqual(self.file.read_bytes(), b"alien!")

    def test_reject_plaintext_and_redirect(self):
        self.url = "http://example.invalid/model"
        with self.assertRaises(ValueError):
            self.fetch()
        with self.assertRaises(ValueError):
            b._SecureRedirect().redirect_request(None, None, 302, "", {}, self.url)
        self.request.assert_not_called()

    def test_platforms_and_gpu_eligibility(self):
        with (patch.object(b.platform, "system") as system,
              patch.object(b.platform, "machine") as arch,
              patch.object(b.subprocess, "run") as query):
            system.return_value, arch.return_value = "Darwin", "arm64"
            self.assertEqual(b._platform(False), ("macos-arm64", "metal"))
            self.assertEqual(b._platform(True), ("macos-arm64", "cpu"))
            arch.return_value = "x86_64"
            self.assertEqual(b._platform(False), ("macos-x64", "metal"))
            system.return_value = "Linux"
            query.return_value.stdout = "570.3, 4096\n555.2, 12288"
            self.assertEqual(b._platform(False), ("ubuntu-x64", "cpu"))
            query.return_value.stdout = "570.3, 8192"
            self.assertEqual(b._platform(False), ("ubuntu-cuda-12.8-x64", "cuda"))
            system.return_value, arch.return_value = "Windows", "AMD64"
            self.assertEqual(b._platform(False), ("win-cuda-12.4-x64", "cuda"))
            self.assertEqual(b._platform(True), ("win-cpu-x64", "cpu"))
            arch.return_value = "aarch64"
            with self.assertRaises(RuntimeError):
                b._platform(False)

    def test_windows_prepare_rebuilds_from_verified_archives(self):
        assets = {}
        names = ["llama-b11000-bin-win-cuda-12.4-x64.zip", "cudart-llama-bin-win-cuda-12.4-x64.zip"]
        for name, binary in zip(names, ["llama-server.exe", "cudart.dll"], strict=True):
            self.assertIn(name, b.ASSETS)
            archive = self.root / name
            with zipfile.ZipFile(archive, "w") as z:
                z.writestr("bundle/" + binary, b"verified")
            assets[name] = expected(archive.read_bytes())
        self.file.write_bytes(b"model")
        with (patch.object(b, "MODEL", expected(b"model")), patch.object(b, "ASSETS", assets),
              patch.object(b, "_platform", return_value=("win-cuda-12.4-x64", "cuda"))):
            server, model, backend = b.prepare(self.root, self.status.append)
            self.assertEqual((model, backend), (self.file, "cuda"))
            self.assertEqual((server.parent / "cudart.dll").read_bytes(), b"verified")
            server.write_bytes(b"corrupt")
            b.prepare(self.root, self.status.append)
            self.assertEqual(server.read_bytes(), b"verified")
            self.request.assert_not_called()

    def test_archive_paths_and_symlink_escape(self):
        dest = self.root / "stage"
        dest.mkdir()
        archive = self.root / "archive.zip"
        for name in ["../outside", "/absolute", "D:/outside", r"dir\..\outside", "AUX.dll", "name:stream"]:
            with zipfile.ZipFile(archive, "w") as z:
                z.writestr(name, "unsafe")
            with self.assertRaises(ValueError):
                b._extract(archive, dest)
        archive = self.root / "archive.tar.gz"
        for target in ["../outside", "/absolute", "lib.so"]:
            with tarfile.open(archive, "w:gz") as tar:
                item = tarfile.TarInfo("lib.so")
                item.type, item.linkname = tarfile.SYMTYPE, target
                tar.addfile(item)
            with self.assertRaises(ValueError):
                b._extract(archive, dest)
        self.assertEqual(list(dest.iterdir()), [])
        self.assertFalse((self.root / "outside").exists())

    def test_local_library_aliases_and_cache_symlink_guard(self):
        try:
            self.part.symlink_to("outside")
        except OSError:
            self.skipTest("Local symlink creation unavailable")
        with self.assertRaises(ValueError):
            self.fetch()
        self.request.assert_not_called()
        archive = self.root / "archive.tar.gz"
        with tarfile.open(archive, "w:gz") as tar:
            for name, target in [("lib.so", "lib.so.2"), ("lib.so.2", "lib.so.2.1")]:
                item = tarfile.TarInfo("release/" + name)
                item.type, item.linkname = tarfile.SYMTYPE, target
                tar.addfile(item)
            item = tarfile.TarInfo("release/lib.so.2.1")
            item.size = 3
            tar.addfile(item, BytesIO(b"lib"))
        b._extract(archive, self.root)
        self.assertEqual((self.root / "lib.so").read_bytes(), b"lib")


if __name__ == "__main__":
    unittest.main()
