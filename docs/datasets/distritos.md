---
dataset:
  id: distritos
  fonte: ibge-referencia
  titulo: "Distritos do Brasil"
  resumo: "Tabela dos distritos, cada um com o município e a hierarquia territorial do município."
  orgao: Instituto Brasileiro de Geografia e Estatística (IBGE)
  pagina_oficial: https://servicodados.ibge.gov.br/api/docs/localidades
  licenca: "Sem licença declarada pela API; dados abertos do IBGE. Cite o IBGE como fonte."
  periodicidade: "sem calendário fixo; a API reflete a base vigente, que muda quando o IBGE cria, extingue ou reclassifica localidades"
  cobertura: {inicio: 2026-12, fim: em-curso}
  unidade: "um distrito"
  granularidade: {espacial: "distrito", temporal: "fotografia da base vigente na data da coleta"}
  formato_bruto: "JSON em UTF-8 (lista de objetos, `view=nivelado`: uma linha por localidade, chaves com hífen)"
  lake: {estado: convertido, particoes: [], chave: [codigo_distrito], colunas: 18}
  dados_pessoais: nenhum
  eras:
    - {desde: "2017-01", mudanca: "Regiões geográficas imediatas e intermediárias substituem microrregiões e mesorregiões; a API mantém as duas divisões"}
  revisado_em: 2026-12-19
  versao_fetcher: 0.2.0
---

# Distritos do Brasil

## Resumo

Tabela dos distritos brasileiros (o nível abaixo do município), cada um com o código de 9 dígitos, o município a que pertence e toda a hierarquia territorial do município. Todo município tem pelo menos um distrito (a sede).

## Ficha técnica

<!-- gerado:ficha -->

| Campo | Valor |
|---|---|
| Dataset | `ibge-referencia/distritos` |
| Órgão | Instituto Brasileiro de Geografia e Estatística (IBGE) |
| Página oficial | https://servicodados.ibge.gov.br/api/docs/localidades |
| Licença | Sem licença declarada pela API; dados abertos do IBGE. Cite o IBGE como fonte. |
| Periodicidade | sem calendário fixo; a API reflete a base vigente, que muda quando o IBGE cria, extingue ou reclassifica localidades |
| Cobertura | 2026-12 a em-curso |
| Unidade (uma linha) | um distrito |
| Granularidade | espacial: distrito; temporal: fotografia da base vigente na data da coleta |
| Formato bruto | JSON em UTF-8 (lista de objetos, `view=nivelado`: uma linha por localidade, chaves com hífen) |
| Estado no lake | convertido |
| Partições | — |
| Chave | `codigo_distrito` |
| Colunas | 18 |
| Unidades de medida | — |
| Dados pessoais | nenhum |
| Eras | 2017-01: Regiões geográficas imediatas e intermediárias substituem microrregiões e mesorregiões; a API mantém as duas divisões |
| Revisado em | 2026-12-19 |
| Versão do fetcher | 0.2.0 |

## Origem e coleta

- O fetcher baixa `https://servicodados.ibge.gov.br/api/v1/localidades/distritos?view=nivelado`, um JSON de cerca de 5,2 MB.
- A API não informa `ETag` nem `Last-Modified` e recusa `HEAD` com 405. A política é `remote_only`: o conteúdo decide, por sha256, e uma resposta igual à última versão não cria arquivo novo.
- No bruto, o arquivo fica em `distritos/distritos@AAAAMMDD.json`, com a data da coleta.
- Antes de entrar no acervo, o JSON é conferido (lista não vazia, objetos com as chaves de distrito, município e UF); resposta inválida é recusada.
- Coletado e conferido em 2026-12-09.

## Conteúdo

- Unidade de análise: um distrito.
- Cobertura real em 2026-12-09: 10.751 distritos em 5.571 municípios (todos os municípios têm ao menos um distrito).
- Um distrito (`510183705`, do município `5101837`) não tem microrregião nem mesorregião, como o município.
- Cada linha repete a hierarquia do município; não há atributo próprio do distrito além do código e do nome.

## Variáveis

As descrições seguem a documentação da API de localidades do IBGE e foram conferidas contra a resposta de 2026-12-09. As colunas do lake têm nomes descritivos em português, definidos no contrato de colunas do fetcher; a coluna `Na fonte` traz a chave do JSON. Os códigos, que a fonte envia como número, viram texto.

| Coluna no lake | Na fonte | Tipo | Descrição | Unidade / códigos | Período |
|---|---|---|---|---|---|
| `codigo_distrito` | `distrito-id` | texto | Código IBGE do distrito, com nove dígitos (os sete do município mais dois do distrito). Chave da tabela. | — | — |
| `nome_distrito` | `distrito-nome` | texto | Nome do distrito, como a fonte publica. | — | — |
| `codigo_municipio_ibge` | `municipio-id` | texto | Código IBGE do município do distrito, com sete dígitos; junta com o dataset de municípios. | — | — |
| `nome_municipio` | `municipio-nome` | texto | Nome do município do distrito. | — | — |
| `codigo_microrregiao` | `microrregiao-id` | texto | Código da microrregião geográfica, divisão anterior a 2017 que a API mantém. Nulo onde o município não tem microrregião. | — | — |
| `nome_microrregiao` | `microrregiao-nome` | texto | Nome da microrregião geográfica. | — | — |
| `codigo_mesorregiao` | `mesorregiao-id` | texto | Código da mesorregião geográfica, divisão anterior a 2017. Nulo onde a microrregião é nula. | — | — |
| `nome_mesorregiao` | `mesorregiao-nome` | texto | Nome da mesorregião geográfica. | — | — |
| `codigo_regiao_imediata` | `regiao-imediata-id` | texto | Código da região geográfica imediata (divisão regional de 2017) do município do distrito. | — | — |
| `nome_regiao_imediata` | `regiao-imediata-nome` | texto | Nome da região geográfica imediata. | — | — |
| `codigo_regiao_intermediaria` | `regiao-intermediaria-id` | texto | Código da região geográfica intermediária que contém a região imediata. | — | — |
| `nome_regiao_intermediaria` | `regiao-intermediaria-nome` | texto | Nome da região geográfica intermediária. | — | — |
| `codigo_uf` | `UF-id` | texto | Código IBGE da Unidade da Federação, com dois dígitos. | — | — |
| `sigla_uf` | `UF-sigla` | texto | Sigla da Unidade da Federação, com duas letras maiúsculas. | — | — |
| `nome_uf` | `UF-nome` | texto | Nome da Unidade da Federação. | — | — |
| `codigo_regiao` | `regiao-id` | texto | Código da Grande Região do país, de 1 a 5. | — | — |
| `sigla_regiao` | `regiao-sigla` | texto | Sigla da Grande Região: N, NE, SE, S ou CO. | — | — |
| `nome_regiao` | `regiao-nome` | texto | Nome da Grande Região: Norte, Nordeste, Sudeste, Sul ou Centro-Oeste. | — | — |

## No lake

- Dataset `ibge-referencia/distritos`, sem partição: um Parquet (`distritos.parquet`) com a versão vigente do bruto.
- Nenhuma chave do JSON é descartada. Não há coluna derivada.
- O Parquet é tipado (`quantilica.schema_version` 2): os nomes e os tipos das colunas vêm do contrato de colunas do fetcher (`contratos/<dataset>.columns.toml`), que também guarda a chave do JSON de cada coluna. Os códigos que a fonte envia como número viram texto, sem zeros acrescentados. Uma chave nova no JSON que o contrato não declara faz a conversão do arquivo falhar, com o nome da chave na mensagem.
- Nomes das colunas na versão anterior do lake (as da fonte em `snake_case` ASCII, como `uf_sigla`), para quem tem consumidor a migrar: `distrito_id` → `codigo_distrito`; `distrito_nome` → `nome_distrito`; `municipio_id` → `codigo_municipio_ibge`; `municipio_nome` → `nome_municipio`; `microrregiao_id` → `codigo_microrregiao`; `microrregiao_nome` → `nome_microrregiao`; `mesorregiao_id` → `codigo_mesorregiao`; `mesorregiao_nome` → `nome_mesorregiao`; `regiao_imediata_id` → `codigo_regiao_imediata`; `regiao_imediata_nome` → `nome_regiao_imediata`; `regiao_intermediaria_id` → `codigo_regiao_intermediaria`; `regiao_intermediaria_nome` → `nome_regiao_intermediaria`; `uf_id` → `codigo_uf`; `uf_sigla` → `sigla_uf`; `uf_nome` → `nome_uf`; `regiao_id` → `codigo_regiao`; `regiao_sigla` → `sigla_regiao`; `regiao_nome` → `nome_regiao`. A mudança de nomes e tipos exige reconstruir o lake da fonte a partir do bruto; `convert --force` por cima de um lake antigo misturaria colunas antigas e novas.
- Valores nulos da fonte continuam nulos.

## Cuidados de uso

- **A sede costuma ter o nome do município**: 5.570 dos 10.751 distritos têm o mesmo nome do município. A API não marca a sede; essa igualdade é só um indício, e um município não tem distrito homônimo.
- **Junte o município pelo código de 7 dígitos** (`codigo_municipio_ibge`), não pelo nome: há municípios homônimos em UFs diferentes.
- A tabela é uma fotografia: distrito criado ou extinto muda a próxima coleta, e o lake guarda só a versão vigente.
- Conferido em 2026-12-09: todo `codigo_municipio_ibge` dos distritos existe em `municipios`, com a mesma região imediata e intermediária.

## Exemplos

Municípios com mais distritos.

```python
import duckdb

duckdb.sql("""
    SELECT codigo_municipio_ibge, nome_municipio, sigla_uf, count(*) AS distritos
    FROM read_parquet('lake/ibge-referencia/distritos/*.parquet')
    GROUP BY ALL
    ORDER BY distritos DESC
    LIMIT 10
""").show()
```

## Referências

- API de localidades do IBGE: https://servicodados.ibge.gov.br/api/docs/localidades
