"""Plugin do SDK sem rede: ``httpx2.MockTransport`` faz o papel da API do IBGE."""

from __future__ import annotations

import datetime as dt
import json
from collections.abc import Callable, Iterator
from pathlib import Path

import httpx2
import pytest
from quantilica.core.exceptions import FetchError
from quantilica.core.http import HttpClient
from quantilica.core.manifests import manifest_sidecar_path, read_sidecar_source_meta

from ibge_referencia_fetcher.catalog import list_datasets
from ibge_referencia_fetcher.constants import API_HOST
from ibge_referencia_fetcher.plugin import (
    REMOTE_ONLY_REASON,
    build_client,
    fetcher,
    host_policy,
)

from .helpers import FIXTURES

Handler = Callable[[httpx2.Request], httpx2.Response]


def _client(handler: Handler) -> HttpClient:
    return HttpClient(attempts=1, transport=httpx2.MockTransport(handler))


@pytest.fixture
def troca_cliente() -> Iterator[Callable[[Handler], None]]:
    original = fetcher.client

    def install(handler: Handler) -> None:
        fetcher.client = _client(handler)

    yield install
    fetcher.client = original


def _api(
    body: bytes, *, head_status: int = 405, content_type: str = "application/json"
) -> Handler:
    """A API do IBGE: HEAD dá 405, GET devolve o corpo (sem ETag nem Last-Modified)."""

    def handler(request: httpx2.Request) -> httpx2.Response:
        if request.method == "HEAD":
            return httpx2.Response(head_status)
        return httpx2.Response(
            200, content=body, headers={"content-type": content_type}
        )

    return handler


def _estados() -> bytes:
    return (FIXTURES / "estados.json").read_bytes()


def test_cliente_tem_politica_para_o_host_da_api() -> None:
    policy = build_client().host_policies[API_HOST]
    assert policy == host_policy()
    assert policy.backoff_base is not None and policy.max_concurrency <= 2


def test_check_com_head_405_usa_o_get_e_manda_baixar(
    tmp_path: Path, troca_cliente: Callable[[Handler], None]
) -> None:
    troca_cliente(_api(_estados()))
    (entry,) = list_datasets("estados")

    item = fetcher.check_entry(entry, tmp_path)

    assert item.action == "download"
    assert item.reason == REMOTE_ONLY_REASON
    assert item.dataset == "estados" and item.id == "estados"
    assert item.local_exists is False


def test_check_404_e_indisponivel(
    tmp_path: Path, troca_cliente: Callable[[Handler], None]
) -> None:
    troca_cliente(lambda request: httpx2.Response(404))
    (entry,) = list_datasets("paises")

    item = fetcher.check_entry(entry, tmp_path)

    assert item.action == "skip-unavailable" and item.reason == "remote-404"


def test_check_com_falha_do_servidor_ainda_manda_baixar(
    tmp_path: Path, troca_cliente: Callable[[Handler], None]
) -> None:
    troca_cliente(lambda request: httpx2.Response(500))
    (entry,) = list_datasets("paises")

    item = fetcher.check_entry(entry, tmp_path)

    assert item.action == "download"
    assert item.reason.startswith("metadata-unavailable")


def test_sync_grava_o_bruto_com_carimbo_e_procedencia(
    tmp_path: Path, troca_cliente: Callable[[Handler], None]
) -> None:
    troca_cliente(_api(_estados()))
    (entry,) = list_datasets("estados")

    out = fetcher.download_entry(entry, tmp_path)

    assert out == tmp_path / "estados" / f"estados@{dt.date.today():%Y%m%d}.json"
    assert out.read_bytes() == _estados()
    meta = read_sidecar_source_meta(out)
    assert meta is not None
    assert meta.last_modified is None and meta.modified_source == "coleta"


def test_resposta_igual_a_versao_anterior_nao_cria_versao(
    tmp_path: Path, troca_cliente: Callable[[Handler], None]
) -> None:
    """Mesmo conteúdo em outro dia: o SDK devolve a versão que já existe (sha256)."""
    troca_cliente(_api(_estados()))
    (entry,) = list_datasets("estados")
    out = fetcher.download_entry(entry, tmp_path)
    antiga = out.with_name("estados@20260101.json")
    out.rename(antiga)
    manifest_sidecar_path(out).rename(manifest_sidecar_path(antiga))

    again = fetcher.download_entry(entry, tmp_path)

    assert again == antiga
    assert sorted(p.name for p in (tmp_path / "estados").iterdir()) == [
        "estados@20260101.json",
        "estados@20260101.json.manifest.json",
    ]


def test_conteudo_diferente_cria_versao_nova_e_guarda_a_antiga(
    tmp_path: Path, troca_cliente: Callable[[Handler], None]
) -> None:
    troca_cliente(_api(_estados()))
    (entry,) = list_datasets("estados")
    out = fetcher.download_entry(entry, tmp_path)
    antiga = out.with_name("estados@20260101.json")
    out.rename(antiga)
    manifest_sidecar_path(out).rename(manifest_sidecar_path(antiga))
    novo = json.loads(_estados())
    novo[0]["UF-nome"] = "Outro nome"
    troca_cliente(_api(json.dumps(novo).encode()))

    again = fetcher.download_entry(entry, tmp_path)

    assert again == out and antiga.exists()  # nada se apaga


@pytest.mark.parametrize(
    "body",
    [
        b"[]",  # lista vazia
        b'[{"UF-id": 11}]',  # faltam chaves
        b'[{"UF-id": 11, "UF-sigla": "RO"',  # cortado
        b"<html><body>Manutencao</body></html>",
    ],
)
def test_conteudo_invalido_nao_entra_no_acervo(
    tmp_path: Path, troca_cliente: Callable[[Handler], None], body: bytes
) -> None:
    troca_cliente(_api(body))
    (entry,) = list_datasets("estados")

    with pytest.raises(FetchError):
        fetcher.download_entry(entry, tmp_path)

    pasta = tmp_path / "estados"
    assert not pasta.exists() or list(pasta.iterdir()) == []


def test_malha_em_svg_nao_entra_no_acervo(
    tmp_path: Path, troca_cliente: Callable[[Handler], None]
) -> None:
    """O ``+`` mal codificado faz a API devolver SVG: a conferência recusa."""
    troca_cliente(_api(b'<?xml version="1.0"?><svg/>', content_type="image/svg+xml"))
    entry = next(e for e in list_datasets("malhas") if e["uf"] == "DF")

    with pytest.raises(FetchError):
        fetcher.download_entry(entry, tmp_path)


def test_malha_valida_entra_no_acervo(
    tmp_path: Path, troca_cliente: Callable[[Handler], None]
) -> None:
    pedidos: list[str] = []

    def handler(request: httpx2.Request) -> httpx2.Response:
        pedidos.append(str(request.url))
        return httpx2.Response(200, content=(FIXTURES / "malha_df.json").read_bytes())

    troca_cliente(handler)
    entry = next(e for e in list_datasets("malhas") if e["uf"] == "DF")

    out = fetcher.download_entry(entry, tmp_path)

    assert out.parent.name == "malhas" and out.name.startswith("malha-municipios-df@")
    # O ``+`` de ``vnd.geo+json`` sai codificado no pedido.
    assert "formato=application%2Fvnd.geo%2Bjson" in pedidos[0] or (
        "formato=application/vnd.geo%2Bjson" in pedidos[0]
    )


def test_sync_de_ponta_a_ponta_dos_cinco_snapshots_e_uma_malha(
    tmp_path: Path, troca_cliente: Callable[[Handler], None]
) -> None:
    from .helpers import FIXTURE_FILES

    corpos = {
        e["url"]: (FIXTURES / FIXTURE_FILES[e["group"]]).read_bytes()
        for e in list_datasets()
        if e["group"] in FIXTURE_FILES
    }
    df = next(e for e in list_datasets("malhas") if e["uf"] == "DF")
    corpos[df["url"]] = (FIXTURES / "malha_df.json").read_bytes()

    def handler(request: httpx2.Request) -> httpx2.Response:
        corpo = corpos.get(str(request.url))
        if corpo is None:
            return httpx2.Response(404)
        return httpx2.Response(200, content=corpo)

    troca_cliente(handler)
    baixados = [
        fetcher.download_entry(e, tmp_path)
        for e in list_datasets()
        if e["url"] in corpos
    ]

    assert len(baixados) == 6
    assert all(p.exists() for p in baixados)
