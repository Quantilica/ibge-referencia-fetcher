"""Apoio dos testes: fixtures gravadas da API do IBGE."""

from __future__ import annotations

import gzip
import json
from pathlib import Path
from typing import Any

FIXTURES = Path(__file__).parent / "fixtures"

# Dataset -> arquivo gravado da API (amostras pequenas; ``municipios_completo``
# é a lista inteira, em gzip).
FIXTURE_FILES: dict[str, str] = {
    "municipios": "municipios_amostra.json",
    "distritos": "distritos_amostra.json",
    "estados": "estados.json",
    "paises": "paises_amostra.json",
    "cnae-subclasses": "cnae_subclasses_amostra.json",
}


def load_fixture(name: str) -> Any:
    """JSON de ``tests/fixtures/<name>`` (``.gz`` é descompactado)."""
    path = FIXTURES / name
    if name.endswith(".gz"):
        return json.loads(gzip.decompress(path.read_bytes()).decode("utf-8"))
    return json.loads(path.read_text(encoding="utf-8"))
