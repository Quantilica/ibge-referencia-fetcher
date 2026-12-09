# Changelog

Todas as mudanças notáveis deste projeto serão documentadas neste arquivo.

O formato segue [Keep a Changelog](https://keepachangelog.com/pt-BR/1.1.0/),
e este projeto adere ao [Semantic Versioning](https://semver.org/lang/pt-BR/).

## [Unreleased]

### Alterado

- O bruto das malhas passa a `malhas/malhas_<uf>@AAAAMMDD.json` (antes `malhas/malha-municipios-<uf>@...`): o arquivo começa pelo nome da pasta, que é o do grupo e do dataset. O Parquet de cada UF passa a `uf=XX/malhas_<uf>.parquet`.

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
