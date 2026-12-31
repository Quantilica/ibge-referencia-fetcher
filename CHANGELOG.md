# Changelog

Todas as mudanças notáveis deste projeto serão documentadas neste arquivo.

O formato segue [Keep a Changelog](https://keepachangelog.com/pt-BR/1.1.0/),
e este projeto adere ao [Semantic Versioning](https://semver.org/lang/pt-BR/).

## [Unreleased]

### Alterado

- **O que era cópia local passa a vir do `quantilica-core` e do `quantilica-analytics` (kit do fetcher).** `cli.py` usa `load_host_app`/`standalone_main`; o `convert` do plugin vem de `lazy_lake_convert`; `contrato()` e a mensagem de erro em uma linha usam `load_packaged_contract` e `one_line` do `quantilica-analytics`; a `DatasetEntry` (com o construtor `static_dataset`) parte de `quantilica.core.catalog`. Os testes de molde (identidade, CLI autônoma, `convert` sem o extra e documentação) viram uma classe de `quantilica.core.testing`; o que é próprio da fonte continua nos testes daqui. Nada muda na saída dos comandos; a CLI autônoma deixa de alterar `sys.argv` (no Windows, com `quantilica-core` até a 0.44.0, ela também deixa de expandir `~`, variáveis de ambiente e curingas nos argumentos). Os pisos sobem para `quantilica-core>=0.43.0` e `quantilica-analytics>=0.25.0`.
- Coluna do contrato que o JSON da fonte não traz deixa de ser gravada como coluna nula: fica fora do Parquet e listada em `quantilica.missing_columns` no rodapé (comportamento do `quantilica-analytics` 0.24.0, piso do extra `analysis`). Nenhum dataset do lake atual é afetado, pois a API traz todas as chaves declaradas.

## [0.2.0] - 2026-12-19

### Adicionado

- **Contrato de colunas por dataset** (`src/ibge_referencia_fetcher/contratos/<dataset>.columns.toml`, empacotado com o fetcher e lido por `ibge_referencia_fetcher.lake.contrato()`): nome descritivo, chave do JSON na fonte e descrição de cada coluna dos seis datasets. A tabela Variáveis das páginas em `docs/datasets/` passa a derivar dele.

### Alterado

- **BREAKING (para quem lê o lake): o Parquet passa a ser tipado e os nomes das colunas mudam** (`contract_version` 2, `quantilica.schema_version` 2). Os nomes seguem o padrão do lake (português, descritivos) e o glossário conformado: `municipio_id` → `codigo_municipio_ibge`, `municipio_id_6` → `codigo_municipio_ibge_6_digitos`, `municipio_nome` → `nome_municipio`, `uf_id` → `codigo_uf`, `uf_sigla` → `sigla_uf`, `uf_nome` → `nome_uf`, `regiao_imediata_id` → `codigo_regiao_imediata`, `pais_m49` → `codigo_pais`, `pais_iso_alpha_3` → `sigla_pais_iso_alfa_3`, `id` → `codigo_subclasse`, `secao_id` → `codigo_secao`, `codarea` → `codigo_municipio_ibge`, `geometry` → `geometria_geojson` (a lista completa está na seção "No lake" de cada página). Os códigos continuam texto. Um lake gerado por versões anteriores precisa ser reconstruído (`convert --force` não basta: misturaria colunas antigas e novas).
- **BREAKING:** em `cnae-subclasses`, as três listas de textos (`observacoes`, `atividades` e `classe_observacoes`) deixam de ser listas do Parquet e passam a texto JSON (`observacoes_subclasse_json`, `atividades_subclasse_json`, `observacoes_classe_json`), porque o contrato de colunas ainda não tem tipo de lista.
- Uma chave do JSON que o contrato não declara faz a conversão do arquivo falhar, com o nome da chave na mensagem; antes ela era gravada como coluna.
- Em `malhas`, `geom_wkb` e `bbox_*` ficam fora do contrato (nomes reservados do lake para geometrias) e o motor os grava como vêm; o rodapé do Parquet leva o contrato como nos demais datasets.
- A mensagem de erro de conversão de um arquivo passa a ter todas as linhas do erro do motor (antes, só a primeira), para que o nome da coluna apareça.
- O extra `analysis` passa a depender de um `quantilica-analytics` (e de um `quantilica-core`) com contrato de colunas tipado (`DataContract.from_toml`, `SCHEMA_VERSION`): pisos `quantilica-analytics>=0.22.0` e `quantilica-core>=0.36.0`, as menores versões publicadas com que a suíte passa em ambiente isolado (job `piso` do CI).
- `malhas`: conferidas as 27 UFs (5.570 municípios); o município `5101837` (Boa Esperança do Norte, MT) não tem feição na malha.

### Corrigido

- A conferência do JSON antes de entrar no acervo passa a conferir também o formato dos códigos (município de 7 dígitos, distrito de 9, UF de 2), a sigla da UF, a hierarquia completa da CNAE (classe, grupo, divisão e seção) e coordenadas não vazias nas feições das malhas; antes, uma resposta com qualquer um desses problemas só era recusada na conversão para o lake.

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
