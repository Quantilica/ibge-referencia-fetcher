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
_CODIGO_DISTRITO = re.compile(r"^\d{9}$")
_CODIGO_UF = re.compile(r"^\d{2}$")
_CODIGO_PAIS = re.compile(r"^\d{1,3}$")
_CODIGO_SUBCLASSE = re.compile(r"^\d{7}$")

# Formato dos códigos que a própria coleta confere (o conversor confere de novo,
# pelo contrato): chave da fonte -> padrão. A fonte manda número ou texto.
CODE_PATTERNS: dict[str, re.Pattern[str]] = {
    "municipio-id": _CODAREA,
    "distrito-id": _CODIGO_DISTRITO,
    "UF-id": _CODIGO_UF,
    "pais-M49": _CODIGO_PAIS,
}

# Caminho aninhado que toda linha de cnae-subclasses precisa ter, nível a nível:
# o conversor achata classe -> grupo -> divisao -> secao e quebra sem qualquer um.
_CNAE_NESTED: tuple[str, ...] = ("classe", "grupo", "divisao", "secao")


class PayloadError(ValueError):
    """O JSON baixado não tem a forma que o dataset exige."""


def load_json(path: Path) -> Any:
    """Lê o JSON de ``path`` (UTF-8), levantando :class:`PayloadError` se ilegível."""
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise PayloadError(f"{path.name}: JSON ilegível: {exc}") from exc


def _validate_code(where: str, i: int, row: dict[str, Any], key: str) -> None:
    pattern = CODE_PATTERNS.get(key)
    if pattern is None or key not in row:
        return
    value = row[key]
    if isinstance(value, bool) or not pattern.match(str(value)):
        raise PayloadError(
            f"{where}: item {i} com {key} fora do formato esperado: {value!r}"
        )


def _validate_cnae_row(where: str, i: int, row: dict[str, Any]) -> None:
    if not _CODIGO_SUBCLASSE.match(str(row["id"])):
        raise PayloadError(
            f"{where}: item {i} com id fora do formato de 7 dígitos: {row['id']!r}"
        )
    node: Any = row
    for level in _CNAE_NESTED:
        node = node.get(level) if isinstance(node, dict) else None
        if not isinstance(node, dict):
            raise PayloadError(f"{where}: item {i} sem {level} na hierarquia da CNAE")
        missing = [k for k in ("id", "descricao") if k not in node]
        if missing:
            raise PayloadError(f"{where}: item {i} com {level} sem as chaves {missing}")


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
        for key in CODE_PATTERNS:
            _validate_code(where, i, row, key)
        if "UF-sigla" in row and row["UF-sigla"] not in UF_CODES:
            raise PayloadError(
                f"{where}: item {i} com UF-sigla desconhecida: {row['UF-sigla']!r}"
            )
        if dataset == "cnae-subclasses":
            _validate_cnae_row(where, i, row)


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
        coordinates = (
            geometry.get("coordinates") if isinstance(geometry, dict) else None
        )
        if not isinstance(coordinates, list) or not coordinates or not coordinates[0]:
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
