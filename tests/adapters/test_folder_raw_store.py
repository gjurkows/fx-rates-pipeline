from pathlib import Path
from typing import Final

import pytest

from fx_rates_pipeline.adapters.folder_raw_store import FolderRawStore
from fx_rates_pipeline.core.ports import RawStore

KEY: Final = "nbp/table-a/2026/12/2026-12-01.json"
OTHER_KEY: Final = "nbp/table-a/2026/12/2026-12-02.json"


def files_under(root: Path) -> list[Path]:
    """Every file below root, at any depth (iterdir() only sees the top level)."""
    return sorted(path for path in root.rglob("*") if path.is_file())


def test_folder_raw_store_save_then_load_returns_same_text(
    tmp_path: Path, table_a_day: str
) -> None:
    store = FolderRawStore(root=tmp_path)
    store.save(key=KEY, text=table_a_day)

    loaded_text = store.load(key=KEY)

    assert loaded_text == table_a_day


def test_folder_raw_store_save_creates_month_folders(
    tmp_path: Path, table_a_day: str
) -> None:
    store = FolderRawStore(root=tmp_path)
    store.save(key=KEY, text=table_a_day)

    month_folder = tmp_path / "nbp" / "table-a" / "2026" / "12"
    assert month_folder.is_dir()
    assert files_under(tmp_path) == [month_folder / "2026-12-01.json"]


def test_folder_raw_store_save_twice_keeps_one_file_with_new_text(
    tmp_path: Path, table_a_day: str, table_a_range: str
) -> None:
    store = FolderRawStore(root=tmp_path)
    store.save(key=KEY, text=table_a_day)
    store.save(key=KEY, text=table_a_range)

    assert files_under(tmp_path) == [tmp_path / KEY]
    assert store.load(key=KEY) == table_a_range


def test_folder_raw_store_keeps_keys_apart(tmp_path: Path) -> None:
    store = FolderRawStore(root=tmp_path)
    store.save(key=KEY, text="first day")
    store.save(key=OTHER_KEY, text="second day")

    assert store.load(key=KEY) == "first day"
    assert store.load(key=OTHER_KEY) == "second day"


def test_folder_raw_store_save_writes_utf8(tmp_path: Path) -> None:
    text = "forint (Węgry)"

    store = FolderRawStore(root=tmp_path)
    store.save(key=KEY, text=text)

    assert (tmp_path / KEY).read_bytes() == text.encode("utf-8")


def test_folder_raw_store_load_missing_key_raises(tmp_path: Path) -> None:
    store = FolderRawStore(root=tmp_path)
    store.save(key=KEY, text="first day")

    with pytest.raises(FileNotFoundError):
        store.load(key=OTHER_KEY)


def test_folder_raw_store_fits_raw_store(tmp_path: Path) -> None:
    # mypy does the real check here, not pytest: assigning a FolderRawStore to
    # a variable typed as the port fails type checking if save or load don't
    # match RawStore. pytest only shows that it runs.
    store: RawStore = FolderRawStore(root=tmp_path)

    assert isinstance(store, FolderRawStore)
