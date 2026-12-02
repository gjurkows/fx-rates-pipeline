"""Settings and adapter wiring.

The only module that reads environment variables or names a concrete adapter.
Entry points pass in `os.environ`, ask for a RawStore or a RatesSource, and
never learn which class they got.
"""

from collections.abc import Mapping
from pathlib import Path
from typing import Final, Literal, assert_never

from httpx import Client
from pydantic import BaseModel, ConfigDict

from fx_rates_pipeline.adapters.folder_raw_store import FolderRawStore
from fx_rates_pipeline.adapters.nbp_client import NbpClient
from fx_rates_pipeline.core.ports import RatesSource, RawStore

RawStoreType = Literal["folder"]

RAW_STORE_KEY: Final = "RAW_STORE"
RAW_DIR_KEY: Final = "RAW_DIR"

DEFAULT_RAW_STORE: Final[RawStoreType] = "folder"
DEFAULT_RAW_DIR: Final = "data/raw"

NBP_TIMEOUT_SECONDS: Final = 10.0


class Settings(BaseModel):
    """Checked settings: which raw store to use and where it keeps files."""

    model_config = ConfigDict(frozen=True)

    raw_store: RawStoreType
    raw_dir: Path


def load_settings(env: Mapping[str, str]) -> Settings:
    """Build Settings from environment variables, filling in the defaults.

    Raises pydantic.ValidationError if a value is wrong, e.g. RAW_STORE=flder.
    """
    return Settings.model_validate(
        {
            "raw_store": env.get(RAW_STORE_KEY, DEFAULT_RAW_STORE),
            "raw_dir": env.get(RAW_DIR_KEY, DEFAULT_RAW_DIR),
        }
    )


def build_raw_store(settings: Settings) -> RawStore:
    """The RawStore that settings.raw_store names."""
    match settings.raw_store:
        case "folder":
            return FolderRawStore(root=settings.raw_dir)
        case _:
            # mypy checks this line: if RawStoreType gains a value (say "s3")
            # and no case above handles it, type checking fails here.
            assert_never(settings.raw_store)


def build_rates_source() -> RatesSource:
    """The RatesSource for NBP's public API, with an explicit timeout."""
    return NbpClient(http=Client(timeout=NBP_TIMEOUT_SECONDS))
