from pathlib import Path
import os


PROJECT_ROOT = Path(__file__).resolve().parents[3]
MAX_READ_BYTES = 256 * 1024
MAX_LIST_LIMIT = 200

DENIED_DIRS = {
    ".git",
    ".venv",
    "venv",
    "__pycache__",
    "node_modules",
    ".gradle",
    "build",
    "data",
    "backups",
    "apk-output",
    "drawable_backup_tmp",
}

DENIED_FILES = {
    ".env",
    ".ultron_token",
    "local.properties",
}

DENIED_SUFFIXES = {
    ".db",
    ".sqlite",
    ".sqlite3",
    ".pem",
    ".key",
    ".p12",
    ".pfx",
    ".jks",
    ".keystore",
}

DENIED_NAME_PARTS = {
    "secret",
    "token",
    "credential",
    "private_key",
}

ALLOWED_TEXT_SUFFIXES = {
    ".py",
    ".kt",
    ".kts",
    ".java",
    ".xml",
    ".gradle",
    ".md",
    ".txt",
    ".yml",
    ".yaml",
    ".toml",
    ".sh",
    ".sql",
    ".html",
    ".css",
    ".js",
    ".ts",
    ".properties",
}


class CodingRoomService:
    """Read-only and restricted project file explorer."""

    def __init__(self, project_root=None):
        self.root = Path(project_root or PROJECT_ROOT).resolve(strict=True)

        if not self.root.is_dir():
            raise ValueError("Project root must be a directory")

    @staticmethod
    def _is_sensitive_name(name):
        lowered = name.casefold()

        if lowered in DENIED_FILES:
            return True

        if lowered.endswith(tuple(DENIED_SUFFIXES)):
            return True

        if any(part in lowered for part in DENIED_NAME_PARTS):
            return True

        return False

    def _is_denied(self, relative_path):
        parts = relative_path.parts

        if not parts:
            return False

        if any(part in DENIED_DIRS for part in parts):
            return True

        if any(part.startswith(".") and part not in {
            ".github",
        } for part in parts):
            if parts[-1] != ".gitignore":
                return True

        return self._is_sensitive_name(parts[-1])

    def _resolve_path(self, relative_path):
        if not isinstance(relative_path, str):
            raise ValueError("Path must be a string")

        if len(relative_path) > 1000:
            raise ValueError("Path is too long")

        if "\x00" in relative_path or "\\" in relative_path:
            raise ValueError("Invalid path")

        requested = Path(relative_path or ".")

        if requested.is_absolute():
            raise ValueError("Absolute paths are not allowed")

        if ".." in requested.parts:
            raise ValueError("Parent directory traversal is not allowed")

        if self._is_denied(requested):
            raise PermissionError("This project path is restricted")

        current = self.root

        for part in requested.parts:
            if part in ("", "."):
                continue

            current = current / part

            try:
                if current.is_symlink():
                    raise PermissionError("Symbolic links are not allowed")
            except OSError:
                raise PermissionError("Path cannot be inspected")

        try:
            resolved = current.resolve(strict=True)
            resolved.relative_to(self.root)
        except FileNotFoundError:
            raise FileNotFoundError("Project path not found")
        except (OSError, ValueError):
            raise PermissionError("Path is outside the project")

        if self._is_denied(resolved.relative_to(self.root)):
            raise PermissionError("This project path is restricted")

        return resolved

    def list_directory(self, relative_path=".", limit=100, offset=0):
        if not isinstance(limit, int) or isinstance(limit, bool):
            raise ValueError("Invalid list limit")

        if not isinstance(offset, int) or isinstance(offset, bool):
            raise ValueError("Invalid list offset")

        if not 1 <= limit <= MAX_LIST_LIMIT:
            raise ValueError("Limit must be between 1 and 200")

        if not 0 <= offset <= 100000:
            raise ValueError("Invalid offset")

        directory = self._resolve_path(relative_path)

        if not directory.is_dir():
            raise NotADirectoryError("Path is not a directory")

        entries = []

        try:
            children = sorted(
                directory.iterdir(),
                key=lambda item: item.name.casefold(),
            )

            for child in children:
                child_relative = child.relative_to(self.root)

                if self._is_denied(child_relative):
                    continue

                if child.is_symlink():
                    continue

                try:
                    child.resolve(strict=True).relative_to(self.root)
                except (OSError, ValueError):
                    continue

                if child.is_dir():
                    entry_type = "directory"
                    size = None
                elif child.is_file():
                    entry_type = "file"
                    try:
                        size = child.stat().st_size
                    except OSError:
                        continue
                else:
                    continue

                entries.append({
                    "name": child.name,
                    "path": child_relative.as_posix(),
                    "type": entry_type,
                    "size": size,
                })

        except PermissionError:
            raise
        except OSError:
            raise PermissionError("Directory cannot be read")

        total = len(entries)

        return {
            "root": str(self.root),
            "path": relative_path or ".",
            "total": total,
            "offset": offset,
            "limit": limit,
            "entries": entries[offset:offset + limit],
        }

    def read_file(self, relative_path):
        file_path = self._resolve_path(relative_path)

        if not file_path.is_file():
            raise ValueError("Path is not a regular file")

        if file_path.suffix.casefold() not in ALLOWED_TEXT_SUFFIXES:
            raise PermissionError("This file type is not readable")

        try:
            size = file_path.stat().st_size
        except OSError:
            raise PermissionError("File cannot be inspected")

        if size > MAX_READ_BYTES:
            raise ValueError("File exceeds the 256 KB read limit")

        try:
            with file_path.open("rb") as handle:
                content = handle.read(MAX_READ_BYTES + 1)
        except OSError:
            raise PermissionError("File cannot be read")

        if len(content) > MAX_READ_BYTES:
            raise ValueError("File exceeds the 256 KB read limit")

        if b"\x00" in content:
            raise ValueError("Binary files are not supported")

        try:
            text = content.decode("utf-8")
        except UnicodeDecodeError:
            raise ValueError("File is not valid UTF-8 text")

        return {
            "path": file_path.relative_to(self.root).as_posix(),
            "size": len(content),
            "content": text,
            "read_only": True,
        }
