
"""Unit tests for the dataset file scanner."""

import pytest

from microcell_dataset.scanner import FileScanner


def create_dataset_structure(root):
    """Create a sample dataset directory structure."""

    for folder in [
        "images/fish_001",
        "json/fish_001",
        "txt/fish_001",
    ]:
        (root / folder).mkdir(
            parents=True,
            exist_ok=True,
        )


def test_scan_supported_files(tmp_path):
    """Test recursive scanning of supported files."""

    create_dataset_structure(tmp_path)

    (tmp_path / "images/fish_001/frame001.jpg").write_bytes(
        b"image"
    )
    (tmp_path / "images/fish_001/frame002.png").write_bytes(
        b"image"
    )

    (tmp_path / "json/fish_001/frame001.json").write_text(
        "{}",
        encoding="utf-8",
    )

    (tmp_path / "txt/fish_001/frame001.txt").write_text(
        "0 0.5 0.5 0.2 0.2",
        encoding="utf-8",
    )

    result = FileScanner().scan(tmp_path)

    assert result.counts == {
        "image": 2,
        "json": 1,
        "txt": 1,
        "auxiliary": 0,
        "unknown": 0,
    }

    assert result.total_files == 4
    assert len(result.issues) == 0


def test_relative_key_generation(tmp_path):
    """Test matching keys across modality directories."""

    create_dataset_structure(tmp_path)

    (tmp_path / "images/fish_001/frame001.jpg").touch()
    (tmp_path / "json/fish_001/frame001.json").touch()
    (tmp_path / "txt/fish_001/frame001.txt").touch()

    result = FileScanner().scan(tmp_path)

    keys = {
        item.relative_key
        for item in result.files
    }

    assert keys == {"fish_001/frame001"}


def test_json_inside_images_directory(tmp_path):
    """Test JSON files stored alongside original images."""

    image_dir = tmp_path / "images"
    image_dir.mkdir()

    (image_dir / "ADCDefaultImage_339.jpg").touch()
    (image_dir / "ADCDefaultImage_339.json").write_text(
        "{}",
        encoding="utf-8",
    )

    result = FileScanner().scan(tmp_path)

    assert result.counts["image"] == 1
    assert result.counts["json"] == 1

    image_record = next(
        item for item in result.files
        if item.kind == "image"
    )

    json_record = next(
        item for item in result.files
        if item.kind == "json"
    )

    assert image_record.relative_key == json_record.relative_key


def test_mixed_directory_structure(tmp_path):
    """Test scanning without predefined modality directories."""

    mixed_dir = tmp_path / "mixed"
    mixed_dir.mkdir()

    (mixed_dir / "frame001.jpg").touch()
    (mixed_dir / "frame001.json").write_text(
        "{}",
        encoding="utf-8",
    )

    result = FileScanner().scan(tmp_path)

    assert result.counts["image"] == 1
    assert result.counts["json"] == 1
    assert len(result.issues) == 0


def test_auxiliary_files_are_recognized(tmp_path):
    """Test YAML and ZIP classification."""

    create_dataset_structure(tmp_path)

    (tmp_path / "txt/args.yaml").touch()
    (tmp_path / "txt/args 2.yaml").touch()
    (tmp_path / "txt/验证集.zip").touch()

    result = FileScanner().scan(tmp_path)

    assert result.counts["auxiliary"] == 3
    assert result.counts["unknown"] == 0
    assert len(result.issues) == 0


def test_unknown_files_are_reported(tmp_path):
    """Test unrecognized file extension reporting."""

    create_dataset_structure(tmp_path)

    (tmp_path / "images/readme.pdf").touch()

    result = FileScanner().scan(tmp_path)

    assert result.counts["unknown"] == 1
    assert len(result.issues) == 1
    assert "Unrecognized" in result.issues[0].message


def test_hidden_files_are_ignored(tmp_path):
    """Test that hidden files are ignored."""

    create_dataset_structure(tmp_path)

    (tmp_path / "images/.DS_Store").touch()
    (tmp_path / "images/frame001.jpg").touch()

    result = FileScanner().scan(tmp_path)

    assert result.counts["image"] == 1
    assert result.total_files == 1


def test_nonexistent_root_raises_error(tmp_path):
    """Test nonexistent dataset root handling."""

    invalid_root = tmp_path / "not_existing"

    with pytest.raises(FileNotFoundError):
        FileScanner().scan(invalid_root)


def test_file_root_raises_error(tmp_path):
    """Test that a file cannot be used as dataset root."""

    file_path = tmp_path / "not_a_directory"
    file_path.touch()

    with pytest.raises(NotADirectoryError):
        FileScanner().scan(file_path)
