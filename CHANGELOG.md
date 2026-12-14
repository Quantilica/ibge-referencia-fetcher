# Changelog

Todas as mudanças notáveis deste projeto serão documentadas neste arquivo.

O formato segue [Keep a Changelog](https://keepachangelog.com/pt-BR/1.1.0/),
e este projeto adere ao [Semantic Versioning](https://semver.org/lang/pt-BR/).

## [Unreleased]

## [0.1.2] - 2026-12-14

### Corrigido

- Pisos do extra `analysis`: `quantilica-analytics>=0.18.2` e `polars>=1.30.0`. Com o piso antigo (`polars>=1.0.0`), a resolução mínima instalava um polars sem `write_parquet(metadata=)` e as suítes do lake falhavam; o analytics 0.18.2 é a primeira versão que exige o polars 1.30.

### Alterado

- A página `municipios` e o teste de junção municipal deixam de afirmar que o `mun_6_to_7` do analytics erra nas nove exceções do dígito verificador: a partir da 0.20 do `quantilica-analytics` ele devolve o código oficial dessas nove. O teste novo confere o `mun_6_to_7` com a tabela dos 5.571 municípios e aceita as duas versões nas nove exceções, então o piso do analytics não muda; a junção por `municipio_id_6` segue sendo a forma que não depende da versão.

## [0.1.1] - 2026-12-10

### Alterado

- A publicação do wheel passa a gerar atestação de build (proveniência SLSA) e a anexar o arquivo de metadados do pacote (PEP 658) à release.

## [0.1.0] - 2026-12-09

### Adicionado

- Teste que percorre o catálogo inteiro e confere que grupo, pasta do bruto, dataset do lake e prefixo do arquivo coincidem e que os ids seguem a gramática.
- Pacote `ibge-referencia-fetcher` (`quantilica ibge-referencia`), com seis datasets lidos da API de dados abertos do IBGE:
  - `municipios`: código de 7 dígitos, código de 6 dígitos (derivado), microrregião, mesorregião, região geográfica imediata e intermediária, UF e Grande Região;
  - `distritos`, `estados` e `paises` (visão nivelada das localidades, códigos M49 e ISO);
  - `cnae-subclasses`: subclasses da CNAE com a hierarquia até a seção, as notas e as atividades;
  - `malhas`: malha municipal de cada UF em GeoJSON (qualidade mínima), partição `uf`, com WKB e envelope da geometria.
- Coleta por conteúdo (sha256): a API não informa `ETag` nem `Last-Modified` e recusa `HEAD`; o `check` usa `head_or_get`.
- Conferência do JSON antes de entrar no acervo (forma, chaves, prefixo da UF nas malhas).
- Conversor do lake com `inventory()`, nomes de coluna em `snake_case` e códigos como texto, sem descartar nenhuma chave da fonte.
- Documentação dos dados (`docs/`), com o dicionário de todas as variáveis.
