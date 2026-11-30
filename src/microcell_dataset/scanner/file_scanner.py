
"""Recursive file scanner for microscopy datasets.

Classifies files by extension rather than directory location.
Original files are never modified.
"""

import os
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Literal

FileKind = Literal["image", "json", "txt", "auxiliary", "unknown"]


@dataclass(frozen=True, slots=True)
class FileRecord:
    """Information about a discovered dataset file."""

    kind: FileKind
    path: Path
    relative_path: str
    relative_key: str
    suffix: str
    size_bytes: int

    def to_dict(self) -> dict:
        """Convert file information into a JSON-compatible dictionary."""

        return {
            "kind": self.kind,
            "relative_path": self.relative_path,
            "relative_key": self.relative_key,
            "suffix": self.suffix,
            "size_bytes": self.size_bytes,
        }


@dataclass(frozen=True, slots=True)
class ScanIssue:
    """An issue encountered during dataset scanning."""

    path: str
    message: str

    def to_dict(self) -> dict:
        """Convert issue information into a dictionary."""

        return asdict(self)


@dataclass(frozen=True, slots=True)
class ScanResult:
    """Complete result of a dataset scanning operation."""

    dataset_root: Path
    files: tuple[FileRecord, ...]
    issues: tuple[ScanIssue, ...]

    @property
    def counts(self) -> dict[str, int]:
        """Return discovered file counts by category."""

        return {
            "image": sum(item.kind == "image" for item in self.files),
            "json": sum(item.kind == "json" for item in self.files),
            "txt": sum(item.kind == "txt" for item in self.files),
            "auxiliary": sum(
                item.kind == "auxiliary" for item in self.files
            ),
            "unknown": sum(
                item.kind == "unknown" for item in self.files
            ),
        }

    @property
    def total_files(self) -> int:
        """Return the total number of discovered files."""

        return len(self.files)

    def to_dict(self) -> dict:
        """Convert the complete scan result into a dictionary."""

        return {
            "dataset_root": str(self.dataset_root),
            "total_files": self.total_files,
            "counts": self.counts,
            "files": [item.to_dict() for item in self.files],
            "issues": [item.to_dict() for item in self.issues],
        }


class FileScanner:
    """Recursively scan microscopy dataset files.

    Files are classified by extension regardless of their
    directory location.

    Expected and supported file categories:

        Images: JPG, JPEG, PNG, BMP, TIFF, WEBP
        JSON: LabelMe annotation files
        TXT: YOLO annotation files
        Auxiliary: YAML, YML, ZIP

    The scanner never modifies original files.
    """

    DEFAULT_IMAGE_EXTENSIONS = {
        ".jpg",
        ".jpeg",
        ".png",
        ".bmp",
        ".tif",
        ".tiff",
        ".webp",
    }

    AUXILIARY_EXTENSIONS = {
        ".yaml",
        ".yml",
        ".zip",
    }

    MATCH_ROOT_NAMES = {
        "images",
        "json",
        "txt",
    }

    def __init__(
        self,
        image_extensions: set[str] | None = None,
        ignore_hidden: bool = True,
    ) -> None:
        """Initialize the file scanner."""

        extensions = (
            image_extensions
            if image_extensions is not None
            else self.DEFAULT_IMAGE_EXTENSIONS
        )

        self.image_extensions = {
            ext.lower() if ext.startswith(".") else f".{ext.lower()}"
            for ext in extensions
        }

        self.ignore_hidden = ignore_hidden

    def scan(self, dataset_root: str | Path) -> ScanResult:
        """Recursively scan all files under a dataset root."""

        root = Path(dataset_root).expanduser()

        if not root.exists():
            raise FileNotFoundError(
                f"Dataset directory does not exist: {root}"
            )

        if not root.is_dir():
            raise NotADirectoryError(
                f"Dataset root is not a directory: {root}"
            )

        root = root.resolve()

        records: list[FileRecord] = []
        issues: list[ScanIssue] = []

        def handle_walk_error(error: OSError) -> None:
            error_path = (
                Path(error.filename)
                if error.filename
                else root
            )

            issues.append(
                ScanIssue(
                    path=self._relative_path(root, error_path),
                    message=f"Directory access error: {error}",
                )
            )

        for current_dir, dirnames, filenames in os.walk(
            root,
            topdown=True,
            onerror=handle_walk_error,
            followlinks=False,
        ):
            current_path = Path(current_dir)

            retained_dirs = []

            for dirname in sorted(dirnames):
                subdir = current_path / dirname

                if self.ignore_hidden and dirname.startswith("."):
                    continue

                if subdir.is_symlink():
                    issues.append(
                        ScanIssue(
                            path=self._relative_path(root, subdir),
                            message="Symbolic-link directory skipped.",
                        )
                    )
                    continue

                retained_dirs.append(dirname)

            dirnames[:] = retained_dirs

            for filename in sorted(filenames):
                if self.ignore_hidden and filename.startswith("."):
                    continue

                file_path = current_path / filename

                if file_path.is_symlink():
                    issues.append(
                        ScanIssue(
                            path=self._relative_path(root, file_path),
                            message="Symbolic-link file skipped.",
                        )
                    )
                    continue

                if not file_path.is_file():
                    continue

                suffix = file_path.suffix.lower()
                kind = self._classify_file(suffix)

                try:
                    file_size = file_path.stat().st_size
                except OSError as error:
                    issues.append(
                        ScanIssue(
                            path=self._relative_path(root, file_path),
                            message=f"Unable to read file information: {error}",
                        )
                    )
                    continue

                relative_path = self._relative_path(
                    root,
                    file_path,
                )

                relative_key = self._generate_relative_key(
                    root,
                    file_path,
                )

                records.append(
                    FileRecord(
                        kind=kind,
                        path=file_path,
                        relative_path=relative_path,
                        relative_key=relative_key,
                        suffix=suffix,
                        size_bytes=file_size,
                    )
                )

                if kind == "unknown":
                    issues.append(
                        ScanIssue(
                            path=relative_path,
                            message=(
                                "Unrecognized file extension: "
                                f"{suffix or '<none>'}"
                            ),
                        )
                    )

        kind_order = {
            "image": 0,
            "json": 1,
            "txt": 2,
            "auxiliary": 3,
            "unknown": 4,
        }

        records.sort(
            key=lambda item: (
                kind_order[item.kind],
                item.relative_path.casefold(),
            )
        )

        return ScanResult(
            dataset_root=root,
            files=tuple(records),
            issues=tuple(issues),
        )

    def _classify_file(self, suffix: str) -> FileKind:
        """Classify a file according to its extension."""

        if suffix in self.image_extensions:
            return "image"

        if suffix == ".json":
            return "json"

        if suffix == ".txt":
            return "txt"

        if suffix in self.AUXILIARY_EXTENSIONS:
            return "auxiliary"

        return "unknown"

    @classmethod
    def _generate_relative_key(
        cls,
        root: Path,
        file_path: Path,
    ) -> str:
        """Generate a matching key independent of modality directory."""

        relative_path = file_path.relative_to(root)

        parts = relative_path.parts

        if (
            len(parts) > 1
            and parts[0].casefold() in cls.MATCH_ROOT_NAMES
        ):
            parts = parts[1:]

        key_path = Path(*parts).with_suffix("")

        return key_path.as_posix()

    @staticmethod
    def _relative_path(root: Path, path: Path) -> str:
        """Convert an absolute path into a relative path."""

        try:
            return path.relative_to(root).as_posix()
        except ValueError:
            return str(path)
