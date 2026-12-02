from pathlib import Path

import pytest
from pydantic import ValidationError

from fx_rates_pipeline.adapters.folder_raw_store import FolderRawStore
from fx_rates_pipeline.adapters.nbp_client import NbpClient
from fx_rates_pipeline.config import (
    Settings,
    build_rates_source,
    build_raw_store,
    load_settings,
)


def test_load_settings_uses_defaults_when_env_is_empty() -> None:
    settings = load_settings(env={})

    assert settings == Settings(raw_store="folder", raw_dir=Path("data/raw"))


def test_load_settings_reads_raw_store() -> None:
    settings = load_settings(env={"RAW_STORE": "folder"})

    assert settings.raw_store == "folder"


def test_load_settings_reads_raw_dir() -> None:
    settings = load_settings(env={"RAW_DIR": "/tmp/x"})

    assert settings.raw_dir == Path("/tmp/x")


def test_load_settings_rejects_unknown_raw_store() -> None:
    with pytest.raises(ValidationError) as exc_info:
        load_settings(env={"RAW_STORE": "flder"})

    errors = exc_info.value.errors()
    assert [error["loc"] for error in errors] == [("raw_store",)]
    assert errors[0]["input"] == "flder"


def test_load_settings_ignores_other_variables() -> None:
    settings = load_settings(env={"HOME": "/home/someone", "PATH": "/usr/bin"})

    assert settings == load_settings(env={})


def test_build_raw_store_returns_folder_store_at_raw_dir(tmp_path: Path) -> None:
    store = build_raw_store(load_settings(env={"RAW_DIR": str(tmp_path)}))
    key = "nbp/table-a/2026/12/2026-12-01.json"

    store.save(key=key, text="table")

    assert isinstance(store, FolderRawStore)
    assert (tmp_path / key).read_text(encoding="utf-8") == "table"


def test_build_rates_source_returns_nbp_client() -> None:
    source = build_rates_source()

    assert isinstance(source, NbpClient)
