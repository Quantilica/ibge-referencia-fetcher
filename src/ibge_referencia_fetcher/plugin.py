"""Typer plugin for quantilica-cli integration."""

from __future__ import annotations

import datetime as dt
import json
from pathlib import Path
from typing import Any

from quantilica.cli.sdk import (
    CheckPlanItem,
    FetcherApp,
    default_client,
    make_resolve_groups,
)
from quantilica.core.exceptions import FetchError
from quantilica.core.http import HostPolicy, HttpClient, HttpStatusError
from quantilica.core.manifests import manifest_sidecar_path
from quantilica.core.registry import FetcherInfo
from quantilica.core.sync import FreshnessPolicy

from .catalog import GROUP_ALIASES, GROUPS, list_datasets
from .constants import API_HOST
from .storage import DataRepository
from .validate import PayloadError, validate_payload

resolve_groups = make_resolve_groups(GROUPS, GROUP_ALIASES)

_ENTRY_BY_URL: dict[str, dict[str, Any]] = {e["url"]: e for e in list_datasets()}
"""Entrada do catálogo pela URL, para conferir o conteúdo do que foi baixado."""

REMOTE_ONLY_REASON = "remote-only: a API não informa ETag nem Last-Modified"


def host_policy() -> HostPolicy:
    """Política de tráfego do host da API: ritmo curto, 2 requisições por vez.

    O volume é pequeno (6 grupos, 27 malhas), mas as malhas pedem uma
    requisição por UF; o espaçamento evita rajada e um ``429`` pausa o host.
    """
    return HostPolicy(
        min_interval=0.5,
        max_concurrency=2,
        backoff_base=5.0,
    )


def build_client() -> HttpClient:
    """Cliente do SDK com a política de tráfego da API do IBGE."""
    client = default_client()
    client.host_policies[API_HOST] = host_policy()
    return client


def path_builder(
    output_dir: Path, entry: dict[str, Any], last_modified: dt.date | None
) -> Path:
    """Build local storage path for a dataset entry."""
    return DataRepository(output_dir).path_for_entry(entry, last_modified=last_modified)


class IbgeReferenciaFetcherApp(FetcherApp):
    """``FetcherApp`` do ``ibge-referencia``.

    A API do IBGE não manda ``ETag`` nem ``Last-Modified`` e recusa ``HEAD`` com
    405. A política é ``REMOTE_ONLY``: o conteúdo decide, por sha256, e uma
    resposta igual à última versão do bruto não cria versão nova.
    """

    # O sidecar registra que a data de origem é a da coleta, e não uma data
    # desconhecida.
    default_modified_source = "coleta"

    def check_entry(self, entry: dict[str, Any], output_dir: Path) -> CheckPlanItem:
        """Confere que a URL responde (``head_or_get``) e manda baixar.

        Sem ``ETag`` nem ``Last-Modified`` não há como saber, sem baixar, se o
        conteúdo mudou: o veredito é sempre ``download`` quando a URL responde, e o
        sha256 do ``sync`` evita a versão repetida. URL que responde 404 é
        ``skip-unavailable``.
        """
        local = self.path_builder(output_dir, entry, None)
        url = str(entry["url"])
        item = {
            "dataset": str(entry.get("group") or "datasets"),
            "id": str(entry.get("id", "unknown")),
            "url": url,
            "partition": None,
            "local_path": str(local),
            "remote_etag": None,
            "remote_last_modified": None,
            "remote_size": None,
            "local_exists": local.exists(),
            "entry": dict(entry),
        }
        try:
            with self._probe_scope() as client:
                client.head_or_get(url)
        except HttpStatusError as exc:
            if exc.status_code == 404:
                return CheckPlanItem(
                    **item, action="skip-unavailable", reason="remote-404"
                )
            return CheckPlanItem(
                **item, action="download", reason=f"metadata-unavailable: {exc}"
            )
        except Exception as exc:  # noqa: BLE001 - o GET do sync decide
            return CheckPlanItem(
                **item, action="download", reason=f"metadata-unavailable: {exc}"
            )
        return CheckPlanItem(**item, action="download", reason=REMOTE_ONLY_REASON)

    def _download_file(
        self,
        url: str,
        output: Path,
        *args: Any,
        **kwargs: Any,
    ) -> Path:
        """Baixa e confere a forma do JSON antes de deixá-lo no acervo.

        O acervo é só de acréscimo: uma resposta cortada ou de outra forma (lista
        vazia, SVG no lugar do GeoJSON) não pode virar uma versão. Se o arquivo
        acabou de ser criado e não passa na conferência, ele e o seu sidecar saem.
        Quando o ``sha256`` repete uma versão anterior, o SDK devolve essa versão
        (já conferida) e nada é criado.
        """
        existed = output.exists()
        path = super()._download_file(url, output, *args, **kwargs)
        if existed or path != output:
            return path
        entry = _ENTRY_BY_URL.get(url)
        if entry is None:
            return path
        try:
            payload = json.loads(path.read_text(encoding="utf-8"))
            validate_payload(str(entry["group"]), payload, uf=entry.get("uf"))
        except (PayloadError, ValueError, OSError) as exc:
            path.unlink(missing_ok=True)
            manifest_sidecar_path(path).unlink(missing_ok=True)
            raise FetchError(
                f"{url}: conteúdo inválido, não registrado: {exc}"
            ) from exc
        return path


fetcher = IbgeReferenciaFetcherApp(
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
        licenca=(
            "Sem licença declarada pela API; dados abertos do IBGE. "
            "Cite o IBGE como fonte."
        ),
        homepage="https://servicodados.ibge.gov.br/api/docs",
        cadencia="yearly",
        dominio="macroeconomia",
    ),
    groups_dict=GROUPS,
    aliases_dict=GROUP_ALIASES,
    list_datasets=list_datasets,
    path_builder=path_builder,
    default_output=Path("/data/ibge-referencia"),
    freshness_policy=FreshnessPolicy.REMOTE_ONLY,
    client=build_client(),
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
        raise ImportError(
            "Conversão para o lake requer o extra 'analysis'. "
            "Instale com: quantilica install ibge-referencia --extra analysis"
        ) from exc
    return lake.converter.convert(input_dir, lake_dir, datasets=dataset, force=force)


fetcher.command_convert(convert)
fetcher.command_pipeline(convert)


app = fetcher.app
