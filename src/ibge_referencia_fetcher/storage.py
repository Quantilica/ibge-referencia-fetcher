"""File location management for ibge-referencia-fetcher."""

from __future__ import annotations

import datetime as dt
from pathlib import Path
from typing import Any

from quantilica.core.storage import BaseDataRepository, stamp_filename


class DataRepository(BaseDataRepository):
    """Manages local storage for ibge-referencia-fetcher raw files."""

    def __init__(self, root: Path | str) -> None:
        super().__init__(root)

    def path_for_entry(
        self,
        entry: dict[str, Any],
        *,
        last_modified: dt.date | None = None,
    ) -> Path:
        """Compute the local path for a dataset entry.

        O caminho é ``<grupo>/<base_id>@AAAAMMDD.<ext>``. A API do IBGE não manda
        ``Last-Modified``: o carimbo é a data da coleta. O sync decide pelo
        conteúdo (sha256), então uma resposta igual à última versão não cria
        arquivo novo, e o carimbo só muda quando o dado muda.
        """
        group = entry.get("group", "default")
        ext = entry.get("ext", "json")
        base_id = entry.get("base_id", entry.get("id", "dataset"))
        timestamp = last_modified or dt.date.today()
        filename = stamp_filename(base_id, ext, timestamp)
        return self.storage.path_for(f"{group}/{filename}")
