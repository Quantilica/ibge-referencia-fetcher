"""Universal Hive Parquet Lake converter for ibge-referencia-fetcher.

Seis datasets, todos lidos de JSON da API de dados abertos do IBGE:

- ``municipios``, ``distritos``, ``estados``, ``paises``: a visão nivelada das
  localidades (uma linha por localidade, sem objetos aninhados);
- ``cnae-subclasses``: as subclasses da CNAE, com a hierarquia até a seção;
- ``malhas``: a malha municipal de cada UF (GeoJSON), partição ``uf``.

O Parquet é tipado (``quantilica.schema_version`` 2). Cada dataset tem um contrato
de colunas, empacotado em ``contratos/<dataset>.columns.toml`` e lido por
:func:`contrato`: ele dá o nome da coluna no lake, casa com a chave do JSON
(``nome_na_fonte``, ``UF-sigla`` -> ``sigla_uf``) e diz como ler cada valor. Os
códigos que a fonte envia como número (``municipio-id``) viram texto, sem zeros
acrescentados. Uma chave do JSON que o contrato não declara faz a conversão do
arquivo falhar; nenhuma é descartada em silêncio. As únicas colunas que a fonte não
traz são as derivadas, declaradas em :data:`DERIVED_COLUMNS`.

``malhas`` leva também as colunas reservadas do motor (``geom_wkb``, ``bbox_*``), que
ficam fora do contrato: ver :func:`malha_conformada`.
"""

from __future__ import annotations

import json
import logging
import re
from functools import cache
from importlib import resources
from pathlib import Path
from typing import Any, cast

try:
    import polars as pl
    from quantilica.analytics.geo import extract_wkb_and_bbox
    from quantilica.analytics.lake import ConvertResult, LakeError, LakeWriter
    from quantilica.analytics.lake_nomes import RESERVADOS
    from quantilica.analytics.lake_tipos import TiposError, conform_polars
    from quantilica.analytics.schema import DataContract
    from quantilica.core.lake import (
        SCHEMA_VERSION,
        DatasetDescriptor,
        Planned,
        file_key,
        partition_types_for,
        select_current,
    )
except ImportError as exc:
    raise ImportError(
        "ibge_referencia_fetcher.lake requer o extra 'analysis': "
        "uv add 'ibge-referencia-fetcher[analysis]' "
        "--index https://index.quantilica.com/simple/"
    ) from exc

from ibge_referencia_fetcher import __version__

from .constants import SOURCE_ID, UF_CODES
from .validate import load_json, validate_payload

logger = logging.getLogger(__name__)

DATASETS = [
    "municipios",
    "distritos",
    "estados",
    "paises",
    "cnae-subclasses",
    "malhas",
]

DERIVED_COLUMNS: dict[str, tuple[str, ...]] = {
    "municipios": ("codigo_municipio_ibge_6_digitos",),
    "malhas": ("geom_wkb", "bbox_minx", "bbox_miny", "bbox_maxx", "bbox_maxy"),
}
"""Colunas que o conversor acrescenta, por dataset (o resto vem da fonte).

Em ``malhas`` são as colunas reservadas do motor (norma do lake, 9.3); a geometria
em texto GeoJSON (``geometria_geojson``) é a própria geometria da fonte e está no
contrato.
"""

MANIFEST_SUFFIX = ".manifest.json"
_MALHA_FILE = re.compile(r"^malhas_([a-z]{2})$")
_CODE_7 = re.compile(r"^\d{7}$")

CONTRACTS_PACKAGE = "ibge_referencia_fetcher"
CONTRACTS_DIR = "contratos"
CONTRACT_SUFFIX = ".columns.toml"

CODIGO_MUNICIPIO_6 = "codigo_municipio_ibge_6_digitos"


@cache
def contrato(dataset_id: str) -> DataContract:
    """Contrato de colunas empacotado de ``dataset_id`` (em cache).

    O contrato é ``contratos/<dataset_id>.columns.toml`` dentro do pacote, lido por
    :mod:`importlib.resources` para funcionar também a partir de um wheel.

    Raises:
        FileNotFoundError: O dataset não tem contrato empacotado.
        ContratoInvalido: O contrato quebra as regras de um contrato tipado.
    """
    resource = (
        resources.files(CONTRACTS_PACKAGE)
        / CONTRACTS_DIR
        / f"{dataset_id}{CONTRACT_SUFFIX}"
    )
    if not resource.is_file():
        raise FileNotFoundError(
            f"sem contrato de colunas empacotado para {dataset_id!r}"
        )
    return DataContract.from_toml(resource.read_text(encoding="utf-8"))


def localidades_frame(dataset: str, rows: list[dict[str, Any]]) -> pl.DataFrame:
    """DataFrame de um dataset de localidades (visão nivelada), com as chaves do JSON.

    Os nomes são os da fonte (``UF-sigla``) e os códigos ficam como números: quem os
    renomeia e converte em texto é o contrato (:func:`contrato`). Em ``municipios``
    entra ``codigo_municipio_ibge_6_digitos``, o código de 6 dígitos (o de 7 sem o
    dígito verificador), que a fonte não publica, logo depois de ``municipio-id``.
    """
    frame = pl.DataFrame(rows, infer_schema_length=None)
    if dataset == "municipios":
        codes = frame["municipio-id"].cast(pl.Utf8)
        bad = [code for code in codes.to_list() if not _CODE_7.match(str(code))]
        if bad:
            raise ValueError(f"municipio-id fora do formato de 7 dígitos: {bad[:3]}")
        frame = frame.with_columns(codes.str.slice(0, 6).alias(CODIGO_MUNICIPIO_6))
        order = list(frame.columns)
        order.remove(CODIGO_MUNICIPIO_6)
        order.insert(order.index("municipio-id") + 1, CODIGO_MUNICIPIO_6)
        frame = frame.select(order)
    return frame


def _json_list(value: Any) -> str:
    """Lista de textos da fonte como texto JSON (``[]`` se ausente ou nula)."""
    return json.dumps(value or [], ensure_ascii=False, separators=(",", ":"))


def cnae_frame(rows: list[dict[str, Any]]) -> pl.DataFrame:
    """Subclasses da CNAE com a hierarquia achatada em colunas.

    ``classe.grupo.divisao.secao`` vira colunas cujo nome é o caminho da chave no JSON
    (``classe.grupo.id``, ``classe.grupo.divisao.secao.descricao``). As duas listas de
    observações e a de atividades vão como texto JSON, porque o contrato de colunas
    ainda não tem tipo de lista.
    """
    flat: list[dict[str, str]] = []
    for row in rows:
        classe = row["classe"]
        grupo = classe["grupo"]
        divisao = grupo["divisao"]
        secao = divisao["secao"]
        flat.append(
            {
                "id": row["id"],
                "descricao": row["descricao"],
                "observacoes": _json_list(row.get("observacoes")),
                "atividades": _json_list(row.get("atividades")),
                "classe.id": classe["id"],
                "classe.descricao": classe["descricao"],
                "classe.observacoes": _json_list(classe.get("observacoes")),
                "classe.grupo.id": grupo["id"],
                "classe.grupo.descricao": grupo["descricao"],
                "classe.grupo.divisao.id": divisao["id"],
                "classe.grupo.divisao.descricao": divisao["descricao"],
                "classe.grupo.divisao.secao.id": secao["id"],
                "classe.grupo.divisao.secao.descricao": secao["descricao"],
            }
        )
    return pl.DataFrame(flat, schema=dict.fromkeys(flat[0], pl.Utf8))


def malha_frame(payload: dict[str, Any]) -> pl.DataFrame:
    """Uma linha por município da malha: ``codarea``, GeoJSON, WKB e envelope.

    ``geometry`` é a geometria GeoJSON da fonte, serializada sem espaços;
    ``geom_wkb`` e ``bbox_*`` seguem a norma do lake para geometrias (9.3).
    """
    features = payload["features"]
    frame = extract_wkb_and_bbox(features)
    geometry = [
        json.dumps(f["geometry"], ensure_ascii=False, separators=(",", ":"))
        for f in features
    ]
    return frame.insert_column(1, pl.Series("geometry", geometry, dtype=pl.Utf8))


def malha_conformada(frame: pl.DataFrame) -> pl.DataFrame:
    """Aplica o contrato de ``malhas`` às colunas de dados e mantém as reservadas.

    ``geom_wkb`` e ``bbox_*`` são colunas reservadas do motor: não entram no contrato
    e o motor de escrita, com contrato, rejeitaria (``colunas_extras = "erro"``) e
    descartaria colunas que o contrato não declara. Por isso o conversor conforma só
    as colunas de dados (renomeia, converte e confere a taxa de falhas, como o motor) e
    acrescenta as reservadas depois, já no tipo certo.

    Raises:
        LakeError: Uma coluna de dados não conforma ao contrato.
    """
    reserved = [name for name in frame.columns if name in RESERVADOS]
    try:
        conformed = conform_polars(frame.drop(reserved), contrato("malhas"))
    except TiposError as exc:
        raise LakeError(str(exc)) from exc
    return cast("pl.DataFrame", conformed.data).hstack(frame.select(reserved))


def uf_of_malha(path: Path) -> str | None:
    """Sigla da UF no nome do bruto (``malhas_sp@...``), em maiúsculas."""
    match = _MALHA_FILE.match(file_key(path))
    if match is None:
        return None
    uf = match.group(1).upper()
    return uf if uf in UF_CODES else None


def _raw_files(input_dir: Path, dataset: str) -> list[Path]:
    """JSON brutos de ``dataset`` (sem sidecars e restos), todas as versões."""
    directory = input_dir / dataset
    if not directory.is_dir():
        return []
    return sorted(
        p
        for p in directory.glob("*.json")
        if p.is_file()
        and not p.name.endswith(MANIFEST_SUFFIX)
        and not p.name.startswith(".")
    )


def _writer(lake_dir: Path, dataset: str, *, force: bool) -> LakeWriter:
    keys = ["uf"] if dataset == "malhas" else []
    return LakeWriter(
        lake_dir / SOURCE_ID / dataset,
        DatasetDescriptor(
            source_id=SOURCE_ID,
            dataset_id=dataset,
            alias=dataset.replace("-", "_"),
            partition_keys=keys,
            partition_types=partition_types_for(keys),
            schema_version=SCHEMA_VERSION,
        ),
        force=force,
    )


def _one_line(exc: BaseException, limit: int = 600) -> str:
    """A mensagem do erro numa linha, para que uma falha de conversão mostre a coluna.

    A mensagem do motor para um cast que falhou lista as colunas nas linhas depois da
    primeira; guardar só a primeira esconderia qual coluna quebrou.
    """
    parts = [line.strip() for line in str(exc).splitlines() if line.strip()]
    text = " ".join(parts) if parts else repr(exc)
    return text if len(text) <= limit else text[: limit - 1] + "…"


def _build_frame(dataset: str, path: Path, uf: str | None) -> pl.DataFrame:
    """O quadro do bruto, com as chaves da fonte; o contrato dá nomes e tipos."""
    payload = load_json(path)
    validate_payload(dataset, payload, uf=uf)
    if dataset == "malhas":
        return malha_conformada(malha_frame(payload))
    if dataset == "cnae-subclasses":
        return cnae_frame(payload)
    return localidades_frame(dataset, payload)


class IbgeReferenciaLakeConverter:
    """Conversor do lake de ``ibge-referencia`` (entry point ``quantilica.lake``)."""

    source_id = SOURCE_ID

    def datasets(self) -> list[str]:
        """Dataset ids this converter writes to the lake."""
        return list(DATASETS)

    def convert(
        self,
        input_dir: Path,
        lake_dir: Path,
        *,
        datasets: list[str] | None = None,
        force: bool = False,
    ) -> ConvertResult:
        """Converte a versão vigente de cada bruto para o lake.

        Args:
            input_dir: Raiz do acervo bruto (``<dataset>/<arquivo>@AAAAMMDD.json``).
            lake_dir: Raiz do lake.
            datasets: Datasets a converter (todos, se ``None``).
            force: Reconverte mesmo com o sha256 já registrado no lake.

        Returns:
            ConvertResult: Arquivos convertidos, pulados e erros.
        """
        input_dir = Path(input_dir)
        lake_dir = Path(lake_dir)
        result = ConvertResult()
        if not input_dir.is_dir():
            result.errors.append(f"diretório '{input_dir}' não existe")
            return result

        targets = list(DATASETS)
        if datasets:
            unknown = [d for d in datasets if d not in DATASETS]
            result.errors.extend(f"dataset desconhecido: {d}" for d in unknown)
            targets = [d for d in DATASETS if d in datasets]

        for dataset in targets:
            files = cast("list[Path]", select_current(_raw_files(input_dir, dataset)))
            if not files:
                continue
            writer = _writer(lake_dir, dataset, force=force)
            for path in files:
                uf: str | None = None
                partitions: dict[str, Any] = {}
                if dataset == "malhas":
                    uf = uf_of_malha(path)
                    if uf is None:
                        result.errors.append(f"{path.name}: UF não reconhecida")
                        continue
                    partitions = {"uf": uf}
                try:
                    # Em malhas as colunas reservadas ficam fora do contrato (ver
                    # malha_conformada): o motor escreve o quadro já tipado.
                    contract = None if dataset == "malhas" else contrato(dataset)
                    if writer.is_current(
                        path, partitions=partitions, contract=contract
                    ):
                        result.skipped += 1
                        continue
                    frame = _build_frame(dataset, path, uf)
                    written = writer.write_polars(
                        frame,
                        path,
                        partitions=partitions,
                        contract=contract,
                        converter=f"ibge-referencia-fetcher {__version__}",
                    )
                except Exception as exc:  # noqa: BLE001 - um arquivo não derruba os demais
                    result.errors.append(f"{path.name}: {_one_line(exc)}")
                    continue
                if written.status == "skipped":
                    result.skipped += 1
                else:
                    result.converted += 1
        return result

    def inventory(self, input_dir: Path) -> list[Planned]:
        """Um ``Planned`` por arquivo bruto: o dataset que ele alimenta ou o motivo.

        Espelha :meth:`convert`: só a versão vigente de cada arquivo (a de maior
        carimbo ``@``) vira Parquet; as anteriores são ``"superado"``. Pasta que
        não é de um dataset, e arquivo que não é JSON, vêm como ``"nao_tabular"``.
        Sidecars ``*.manifest.json`` e restos ``*.tmp`` ficam de fora.

        Args:
            input_dir: Raiz do acervo bruto (a mesma de ``convert``).

        Returns:
            list[Planned]: Um item por arquivo bruto.
        """
        input_dir = Path(input_dir)
        if not input_dir.is_dir():
            return []

        planned: list[Planned] = []
        for dataset in DATASETS:
            files = _raw_files(input_dir, dataset)
            current = set(cast("list[Path]", select_current(files)))
            for path in files:
                if path not in current:
                    planned.append(Planned(path, skip_reason="superado"))
                elif dataset == "malhas" and uf_of_malha(path) is None:
                    planned.append(Planned(path))
                else:
                    planned.append(Planned(path, dataset=dataset))
        known = {input_dir / d for d in DATASETS}
        for path in sorted(input_dir.rglob("*")):
            if not path.is_file() or path.name.startswith("."):
                continue
            if path.name.endswith((MANIFEST_SUFFIX, ".tmp")):
                continue
            if any(parent in known for parent in path.parents):
                continue
            planned.append(Planned(path, skip_reason="nao_tabular"))
        return planned


converter = IbgeReferenciaLakeConverter()
