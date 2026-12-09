"""Typer plugin for quantilica-cli integration."""

from __future__ import annotations

import datetime as dt
from pathlib import Path
from typing import Any

from quantilica.cli.sdk import FetcherApp, make_resolve_groups
from quantilica.core.registry import FetcherInfo

from .catalog import GROUP_ALIASES, GROUPS, list_datasets
from .storage import DataRepository

resolve_groups = make_resolve_groups(
    GROUPS, {alias: [canon] for alias, canon in GROUP_ALIASES.items()}
)


def path_builder(
    output_dir: Path, entry: dict[str, Any], last_modified: dt.date | None
) -> Path:
    """Build local storage path for a dataset entry."""
    return DataRepository(output_dir).path_for_entry(entry, last_modified=last_modified)


fetcher = FetcherApp(
    name="ibge-referencia",
    help=(
        "Coletor e conversor Lake Hive das referências territoriais e "
        "classificações do IBGE (municípios, distritos, estados, "
        "países, malhas e CNAE)"
    ),
    info=FetcherInfo(
        id="ibge-referencia",
        nome="Referências territoriais e classificações do IBGE",
        orgao="Instituto Brasileiro de Geografia e Estatística (IBGE)",
        licenca="Dados abertos do IBGE; uso livre com citação da fonte",
        homepage="https://servicodados.ibge.gov.br/api/docs",
        cadencia="yearly",
        dominio="macroeconomia",
    ),
    groups_dict=GROUPS,
    aliases_dict={alias: [canon] for alias, canon in GROUP_ALIASES.items()},
    list_datasets=list_datasets,
    path_builder=path_builder,
    default_output=Path("/data/ibge-referencia"),
)


def convert(
    input_dir: Path,
    lake_dir: Path,
    *,
    dataset: list[str] | None = None,
    force: bool = False,
) -> Any:
    """Converte arquivos brutos de ibge-referencia para o lake Hive (Parquet)."""
    try:
        from ibge_referencia_fetcher import lake
    except ImportError as exc:
        raise RuntimeError(
            "Conversão para o lake requer o extra 'analysis'. "
            "Instale com: quantilica install ibge-referencia --extra analysis"
        ) from exc
    return lake.converter.convert(input_dir, lake_dir, datasets=dataset, force=force)


fetcher.command_convert(convert)
fetcher.command_pipeline(convert)


app = fetcher.app
