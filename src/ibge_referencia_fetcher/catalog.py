"""Dataset catalog for ibge-referencia-fetcher.

Seis grupos, um por dataset do lake: o grupo, a pasta do bruto e o dataset têm o
mesmo nome. Os cinco primeiros têm uma entrada cada (um arquivo JSON da API);
``malhas`` tem uma por UF (``malhas/malhas_<uf>@AAAAMMDD.json``).
"""

from __future__ import annotations

from typing import Any

from ._catalog_base import DatasetEntry, GroupInfo, static_dataset
from .constants import (
    CNAE_SUBCLASSES_URL,
    LOCALIDADES_URL,
    MALHAS_QUERY,
    MALHAS_URL,
    UFS,
)

__all__ = [
    "DatasetEntry",
    "GroupInfo",
    "GROUPS",
    "GROUP_ALIASES",
    "list_datasets",
]


def _localidade(group: str, name: str, path: str) -> list[dict[str, Any]]:
    entry = static_dataset(
        group,
        id=group,
        name=name,
        url=f"{LOCALIDADES_URL}/{path}?view=nivelado",
        ext="json",
    )
    return [entry.to_dict()]


def _malhas() -> list[dict[str, Any]]:
    entries = []
    for uf in UFS:
        entry = static_dataset(
            "malhas",
            id=f"malhas_{uf.lower()}",
            name=f"Malha municipal de {uf} (GeoJSON, qualidade mínima)",
            url=f"{MALHAS_URL}/{uf}?{MALHAS_QUERY}",
            ext="json",
        )
        entries.append({**entry.to_dict(), "base_id": "malhas", "uf": uf})
    return entries


GROUPS: dict[str, dict[str, Any]] = {
    "municipios": {
        "name": "Municípios (localidades, visão nivelada)",
        "entries": _localidade("municipios", "Municípios do Brasil", "municipios"),
    },
    "distritos": {
        "name": "Distritos (localidades, visão nivelada)",
        "entries": _localidade("distritos", "Distritos do Brasil", "distritos"),
    },
    "estados": {
        "name": "Estados (localidades, visão nivelada)",
        "entries": _localidade("estados", "Unidades da Federação", "estados"),
    },
    "paises": {
        "name": "Países (localidades, visão nivelada)",
        "entries": _localidade("paises", "Países e territórios", "paises"),
    },
    "cnae-subclasses": {
        "name": "Subclasses da CNAE (CONCLA)",
        "entries": [
            static_dataset(
                "cnae-subclasses",
                id="cnae-subclasses",
                name="Subclasses da CNAE com a hierarquia até a seção",
                url=CNAE_SUBCLASSES_URL,
                ext="json",
            ).to_dict()
        ],
    },
    "malhas": {
        "name": "Malhas municipais por UF (GeoJSON)",
        "entries": _malhas(),
    },
}

# Cada alias aponta para a lista de grupos que ele abre (formato do SDK).
GROUP_ALIASES: dict[str, list[str]] = {
    "localidades": ["municipios", "distritos", "estados", "paises"],
    "cnae": ["cnae-subclasses"],
    "malha": ["malhas"],
    "padrao": list(GROUPS),
}


def list_datasets(group: str | None = None) -> list[dict[str, Any]]:
    """List datasets for a group or all groups."""
    if group is None:
        entries: list[dict[str, Any]] = []
        for g_data in GROUPS.values():
            entries.extend(g_data["entries"])
        return entries

    groups = GROUP_ALIASES.get(group, [group])
    unknown = [g for g in groups if g not in GROUPS]
    if unknown:
        raise ValueError(f"Grupo desconhecido: {group!r}")
    return [e for g in groups for e in GROUPS[g]["entries"]]
