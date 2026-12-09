"""Validação do conteúdo dos JSON antes de entrarem no acervo e no lake.

A API do IBGE responde 200 com um JSON válido, mas um corpo cortado, uma lista
vazia ou uma resposta de outra forma (HTML de manutenção, SVG no lugar do
GeoJSON) não pode virar uma versão do bruto: o acervo é só de acréscimo. Estas
funções são stdlib pura; o download (``plugin``) e o conversor (``lake``) usam
as mesmas.
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from .constants import UF_CODES

__all__ = [
    "PayloadError",
    "load_json",
    "validate_payload",
]

# Chaves que toda linha de cada dataset de localidades e de CNAE precisa ter.
REQUIRED_KEYS: dict[str, tuple[str, ...]] = {
    "municipios": (
        "municipio-id",
        "municipio-nome",
        "regiao-imediata-id",
        "regiao-intermediaria-id",
        "UF-id",
        "UF-sigla",
    ),
    "distritos": ("distrito-id", "distrito-nome", "municipio-id", "UF-sigla"),
    "estados": ("UF-id", "UF-sigla", "UF-nome", "regiao-id"),
    "paises": ("pais-M49", "pais-ISO-ALPHA-3", "pais-nome"),
    "cnae-subclasses": ("id", "descricao", "classe"),
}

_CODAREA = re.compile(r"^\d{7}$")


class PayloadError(ValueError):
    """O JSON baixado não tem a forma que o dataset exige."""


def load_json(path: Path) -> Any:
    """Lê o JSON de ``path`` (UTF-8), levantando :class:`PayloadError` se ilegível."""
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise PayloadError(f"{path.name}: JSON ilegível: {exc}") from exc


def _validate_rows(dataset: str, payload: Any, where: str) -> None:
    if not isinstance(payload, list) or not payload:
        raise PayloadError(f"{where}: esperada uma lista não vazia")
    required = REQUIRED_KEYS[dataset]
    for i, row in enumerate(payload):
        if not isinstance(row, dict):
            raise PayloadError(f"{where}: item {i} não é um objeto")
        missing = [k for k in required if k not in row]
        if missing:
            raise PayloadError(f"{where}: item {i} sem as chaves {missing}")


def _validate_malha(payload: Any, uf: str | None, where: str) -> None:
    if not isinstance(payload, dict) or payload.get("type") != "FeatureCollection":
        raise PayloadError(f"{where}: esperado um GeoJSON FeatureCollection")
    features = payload.get("features")
    if not isinstance(features, list) or not features:
        raise PayloadError(f"{where}: FeatureCollection sem feições")
    sigla = uf.upper() if uf else None
    prefix = UF_CODES.get(sigla) if sigla else None
    for i, feature in enumerate(features):
        props = feature.get("properties") if isinstance(feature, dict) else None
        geometry = feature.get("geometry") if isinstance(feature, dict) else None
        codarea = props.get("codarea") if isinstance(props, dict) else None
        if not isinstance(codarea, str) or not _CODAREA.match(codarea):
            raise PayloadError(f"{where}: feição {i} sem codarea de 7 dígitos")
        if prefix is not None and not codarea.startswith(prefix):
            raise PayloadError(
                f"{where}: feição {i} (codarea {codarea}) não é de {sigla}"
            )
        if not isinstance(geometry, dict) or "coordinates" not in geometry:
            raise PayloadError(f"{where}: feição {i} sem geometria")


def validate_payload(dataset: str, payload: Any, *, uf: str | None = None) -> None:
    """Confere a forma do JSON já lido de ``dataset``.

    Args:
        dataset: Id do dataset (``municipios``, ``malhas``...).
        payload: O JSON decodificado.
        uf: Sigla da UF, para ``malhas`` (confere o prefixo de cada ``codarea``).

    Raises:
        PayloadError: Se a forma não for a esperada.
    """
    where = dataset if uf is None else f"{dataset}/{uf}"
    if dataset == "malhas":
        _validate_malha(payload, uf, where)
    elif dataset in REQUIRED_KEYS:
        _validate_rows(dataset, payload, where)
    else:
        raise PayloadError(f"dataset desconhecido: {dataset}")
