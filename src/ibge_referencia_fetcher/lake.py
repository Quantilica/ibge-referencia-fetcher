"""Universal Hive Parquet Lake converter for ibge-referencia-fetcher."""

from __future__ import annotations

try:
    from quantilica.analytics.lake import DatasetSpec, SpecLakeConverter
except ImportError as exc:
    raise ImportError(
        "ibge_referencia_fetcher.lake requer o extra 'analysis': "
        "uv add 'ibge-referencia-fetcher[analysis]' "
        "--index https://index.quantilica.com/simple/"
    ) from exc

from ibge_referencia_fetcher import __version__

SOURCE_ID = "ibge-referencia"

SPECS: dict[str, DatasetSpec] = {
    # Declarar especificações de conversão DatasetSpec por dataset_id
}

converter = SpecLakeConverter(SOURCE_ID, SPECS, version=__version__)
