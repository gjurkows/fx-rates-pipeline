from pathlib import Path


class FolderRawStore:
    def __init__(self, root: Path) -> None:
        self._root = root

    def save(self, key: str, text: str) -> None:
        path = self._root / key
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    def load(self, key: str) -> str:
        path = self._root / key
        return path.read_text(encoding="utf-8")
