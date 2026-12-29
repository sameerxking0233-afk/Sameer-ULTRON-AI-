import tempfile
import unittest
from pathlib import Path

from app.services.coding_room_service import CodingRoomService


class CodingRoomServiceTests(unittest.TestCase):

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)

        (self.root / "backend").mkdir()
        (self.root / "android").mkdir()
        (self.root / "backend" / "example.py").write_text(
            "print('ULTRON')\n",
            encoding="utf-8",
        )
        (self.root / "README.md").write_text(
            "ULTRON Coding Room",
            encoding="utf-8",
        )

        (self.root / "backend" / ".env").write_text(
            "SECRET=do-not-read",
            encoding="utf-8",
        )

        (self.root / "backend" / ".ultron_token").write_text(
            "private-token",
            encoding="utf-8",
        )

        (self.root / "backend" / "data").mkdir()
        (self.root / "backend" / "data" / "ultron.db").write_bytes(
            b"private database",
        )

        self.service = CodingRoomService(self.root)

    def tearDown(self):
        self.temp.cleanup()

    def test_list_project_root(self):
        result = self.service.list_directory()

        names = {item["name"] for item in result["entries"]}

        self.assertIn("backend", names)
        self.assertIn("android", names)
        self.assertIn("README.md", names)
        self.assertNotIn(".git", names)

    def test_read_normal_python_file(self):
        result = self.service.read_file("backend/example.py")

        self.assertEqual(result["content"], "print('ULTRON')\n")
        self.assertTrue(result["read_only"])

    def test_env_and_token_are_restricted(self):
        for path in (
            "backend/.env",
            "backend/.ultron_token",
        ):
            with self.subTest(path=path):
                with self.assertRaises(PermissionError):
                    self.service.read_file(path)

    def test_database_and_data_directory_are_restricted(self):
        with self.assertRaises(PermissionError):
            self.service.read_file("backend/data/ultron.db")

        with self.assertRaises(PermissionError):
            self.service.list_directory("backend/data")

    def test_parent_directory_traversal_is_rejected(self):
        with self.assertRaises(ValueError):
            self.service.read_file("../outside.py")

    def test_absolute_path_is_rejected(self):
        with self.assertRaises(ValueError):
            self.service.read_file(str(self.root / "README.md"))

    def test_symlink_is_rejected(self):
        outside = self.root.parent / "coding-room-outside-test.txt"
        outside.write_text("outside", encoding="utf-8")

        link = self.root / "outside-link.txt"

        try:
            link.symlink_to(outside)

            with self.assertRaises(PermissionError):
                self.service.read_file("outside-link.txt")
        except (OSError, NotImplementedError):
            self.skipTest("Symlink creation is not supported")

        finally:
            if link.is_symlink():
                link.unlink()
            if outside.exists():
                outside.unlink()

    def test_large_file_is_rejected(self):
        large_file = self.root / "large.py"
        large_file.write_bytes(b"A" * (256 * 1024 + 1))

        with self.assertRaises(ValueError):
            self.service.read_file("large.py")

    def test_binary_file_is_rejected(self):
        binary_file = self.root / "binary.py"
        binary_file.write_bytes(b"print('hello')\x00binary")

        with self.assertRaises(ValueError):
            self.service.read_file("binary.py")


if __name__ == "__main__":
    unittest.main()
