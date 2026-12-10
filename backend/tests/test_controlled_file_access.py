from pathlib import Path

import pytest
from app.platform.workspace.file_access import ControlledFileAccess
from app.platform.workspace.validation import PathTraversalError


@pytest.fixture
def temp_workspace(tmp_path: Path) -> Path:
    ws = tmp_path / "research_ws"
    ws.mkdir()
    (ws / "notes.txt").write_text("research notes", encoding="utf-8")
    (ws / "data.bin").write_bytes(b"\x00\x01\x02\x03")
    sub = ws / "papers"
    sub.mkdir()
    (sub / "paper1.pdf").write_text("pdf dummy content", encoding="utf-8")
    return ws


def test_resolve_valid_relative_paths(temp_workspace: Path) -> None:
    access = ControlledFileAccess(temp_workspace)

    assert access.resolve_path("notes.txt") == (temp_workspace / "notes.txt").resolve()
    assert (
        access.resolve_path("papers/paper1.pdf")
        == (temp_workspace / "papers" / "paper1.pdf").resolve()
    )
    assert access.resolve_path("") == temp_workspace.resolve()
    assert access.resolve_path(".") == temp_workspace.resolve()


def test_resolve_rejection_parent_traversal(temp_workspace: Path) -> None:
    access = ControlledFileAccess(temp_workspace)

    with pytest.raises(PathTraversalError):
        access.resolve_path("../outside.txt")

    with pytest.raises(PathTraversalError):
        access.resolve_path("..\\outside.txt")

    with pytest.raises(PathTraversalError):
        access.resolve_path("papers/../../outside.txt")


def test_resolve_rejection_absolute_path_outside(
    temp_workspace: Path, tmp_path: Path
) -> None:
    access = ControlledFileAccess(temp_workspace)
    outside = tmp_path / "outside_dir" / "secret.txt"

    with pytest.raises(PathTraversalError):
        access.resolve_path(str(outside))

    with pytest.raises(PathTraversalError):
        access.resolve_path("C:\\Windows\\System32")


def test_is_safe_path(temp_workspace: Path) -> None:
    access = ControlledFileAccess(temp_workspace)

    assert access.is_safe_path("notes.txt") is True
    assert access.is_safe_path("papers/paper1.pdf") is True
    assert access.is_safe_path("../escaped.txt") is False
    assert access.is_safe_path("C:\\Windows") is False


def test_file_type_checks(temp_workspace: Path) -> None:
    access = ControlledFileAccess(temp_workspace)

    assert access.exists("notes.txt") is True
    assert access.is_file("notes.txt") is True
    assert access.is_dir("notes.txt") is False

    assert access.exists("papers") is True
    assert access.is_dir("papers") is True
    assert access.is_file("papers") is False

    assert access.exists("non_existent.txt") is False


def test_read_text_and_bytes(temp_workspace: Path) -> None:
    access = ControlledFileAccess(temp_workspace)

    text = access.read_text("notes.txt")
    assert text == "research notes"

    raw = access.read_bytes("data.bin")
    assert raw == b"\x00\x01\x02\x03"

    with pytest.raises(FileNotFoundError):
        access.read_text("missing.txt")

    with pytest.raises(IsADirectoryError):
        access.read_text("papers")


def test_list_dir(temp_workspace: Path) -> None:
    access = ControlledFileAccess(temp_workspace)

    root_items = access.list_dir()
    item_names = [p.name for p in root_items]
    assert "notes.txt" in item_names
    assert "data.bin" in item_names
    assert "papers" in item_names

    sub_items = access.list_dir("papers")
    assert len(sub_items) == 1
    assert sub_items[0].name == "paper1.pdf"

    with pytest.raises(NotADirectoryError):
        access.list_dir("notes.txt")


def test_get_file_info(temp_workspace: Path) -> None:
    access = ControlledFileAccess(temp_workspace)

    info = access.get_file_info("notes.txt")
    assert info["name"] == "notes.txt"
    assert info["is_file"] is True
    assert info["is_dir"] is False
    assert info["extension"] == ".txt"
    assert isinstance(info["size"], int)


def test_get_tree_recursive_deep(temp_workspace: Path) -> None:
    deep_dir = temp_workspace / "a" / "b" / "c" / "d" / "e" / "f"
    deep_dir.mkdir(parents=True)
    (deep_dir / "deep_file.txt").write_text("deep content", encoding="utf-8")

    access = ControlledFileAccess(temp_workspace)
    tree = access.get_tree("", recursive=True)

    # Walk tree to find deep_file.txt
    found = False

    def walk(nodes: list[dict[str, object]]) -> None:
        nonlocal found
        for node in nodes:
            if node["relative_path"] == "a/b/c/d/e/f/deep_file.txt":
                found = True
                return
            if node.get("children"):
                walk(node["children"])  # type: ignore[arg-type]

    walk(tree)
    assert found is True

