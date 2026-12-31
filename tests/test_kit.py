"""Testes-padrão do molde de fetcher (identidade, CLI autônoma, convert, docs)."""

from quantilica.core.testing import FetcherKitTests


class TestKit(FetcherKitTests):
    package = "ibge_referencia_fetcher"
    source_id = "ibge-referencia"
    docs_strict = True
