"""File location management for ibge-referencia-fetcher."""

from __future__ import annotations

import datetime as dt
from pathlib import Path
from typing import Any

from quantilica.core.storage import (
    BaseDataRepository,
    build_stamped_filename,
    format_partition_token,
)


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

        O caminho é ``<grupo>/<grupo>[_<uf>]@AAAAMMDD.<ext>``: o arquivo começa pelo
        nome da pasta, e a malha de cada UF leva a sigla em minúsculas. A API do IBGE
        não manda ``Last-Modified``: o carimbo é a data da coleta. O sync decide pelo
        conteúdo (sha256), então uma resposta igual à última versão não cria
        arquivo novo, e o carimbo só muda quando o dado muda.
        """
        group = entry.get("group", "default")
        ext = entry.get("ext", "json")
        timestamp = last_modified or dt.date.today()
        filename = build_stamped_filename(
            group, format_partition_token(entry), ext=ext, timestamp=timestamp
        )
        return self.storage.path_for(f"{group}/{filename}")
