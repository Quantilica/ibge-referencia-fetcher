---
dataset:
  id: municipios
  fonte: ibge-referencia
  titulo: "Municípios do Brasil"
  resumo: "Tabela dos municípios com código de 7 e de 6 dígitos, microrregião, mesorregião, região imediata e intermediária, UF e Grande Região."
  orgao: Instituto Brasileiro de Geografia e Estatística (IBGE)
  pagina_oficial: https://servicodados.ibge.gov.br/api/docs/localidades
  licenca: "Sem licença declarada pela API; dados abertos do IBGE. Cite o IBGE como fonte."
  periodicidade: "sem calendário fixo; a API reflete a base vigente, que muda quando o IBGE cria, extingue ou reclassifica localidades"
  cobertura: {inicio: 2026-12, fim: em-curso}
  unidade: "um município"
  granularidade: {espacial: "município", temporal: "fotografia da base vigente na data da coleta"}
  formato_bruto: "JSON em UTF-8 (lista de objetos, `view=nivelado`: uma linha por localidade, chaves com hífen)"
  lake: {estado: convertido, particoes: [], chave: [codigo_municipio_ibge], colunas: 17}
  dados_pessoais: nenhum
  eras:
    - {desde: "2017-01", mudanca: "Regiões geográficas imediatas e intermediárias substituem microrregiões e mesorregiões; a API mantém as duas divisões"}
  revisado_em: 2026-12-19
  versao_fetcher: 0.2.0
---

# Municípios do Brasil

## Resumo

Tabela de referência dos municípios brasileiros: o código oficial de 7 dígitos, o de 6 dígitos (sem o dígito verificador, usado por várias fontes de saúde e finanças públicas), o nome e toda a hierarquia territorial: microrregião e mesorregião (divisão anterior a 2017), região geográfica imediata e intermediária (divisão de 2017), UF e Grande Região. Serve de dimensão para juntar bases municipais. **Não traz população nem PIB**: essas séries vêm do SIDRA.

## Ficha técnica

<!-- gerado:ficha -->

| Campo | Valor |
|---|---|
| Dataset | `ibge-referencia/municipios` |
| Órgão | Instituto Brasileiro de Geografia e Estatística (IBGE) |
| Página oficial | https://servicodados.ibge.gov.br/api/docs/localidades |
| Licença | Sem licença declarada pela API; dados abertos do IBGE. Cite o IBGE como fonte. |
| Periodicidade | sem calendário fixo; a API reflete a base vigente, que muda quando o IBGE cria, extingue ou reclassifica localidades |
| Cobertura | 2026-12 a em-curso |
| Unidade (uma linha) | um município |
| Granularidade | espacial: município; temporal: fotografia da base vigente na data da coleta |
| Formato bruto | JSON em UTF-8 (lista de objetos, `view=nivelado`: uma linha por localidade, chaves com hífen) |
| Estado no lake | convertido |
| Partições | — |
| Chave | `codigo_municipio_ibge` |
| Colunas | 17 |
| Unidades de medida | — |
| Dados pessoais | nenhum |
| Eras | 2017-01: Regiões geográficas imediatas e intermediárias substituem microrregiões e mesorregiões; a API mantém as duas divisões |
| Revisado em | 2026-12-19 |
| Versão do fetcher | 0.2.0 |

## Origem e coleta

- O fetcher baixa `https://servicodados.ibge.gov.br/api/v1/localidades/municipios?view=nivelado`, um único JSON de cerca de 2,4 MB.
- A API não informa `ETag` nem `Last-Modified` e recusa `HEAD` com 405 (o `check` usa `head_or_get`). A política é `remote_only`: o conteúdo decide. Uma resposta igual à versão anterior (mesmo sha256) não cria arquivo novo; uma resposta diferente vira uma versão nova, ao lado da antiga.
- No bruto, o arquivo fica em `municipios/municipios@AAAAMMDD.json`, com a data da coleta, e o sidecar `.manifest.json` ao lado.
- Antes de entrar no acervo, o JSON é conferido: lista não vazia, objetos com as chaves de código, nome, região imediata, intermediária e UF. Resposta cortada, vazia ou em outro formato é recusada e não vira versão.
- Coletado e conferido em 2026-12-09.

## Conteúdo

- Unidade de análise: um município.
- Cobertura real em 2026-12-09: 5.571 municípios, em 27 UFs, 510 regiões imediatas e 133 intermediárias; 558 microrregiões e 137 mesorregiões.
- Um município (`5101837`, Boa Esperança do Norte, MT) não tem microrregião nem mesorregião na API. É o único com esses campos nulos.
- Eras: a divisão regional de 2017 (imediatas e intermediárias) substituiu as microrregiões e mesorregiões; a API mantém as duas e o lake as traz lado a lado.

## Variáveis

As descrições seguem a documentação da API de localidades do IBGE e foram conferidas contra a resposta de 2026-12-09. As colunas do lake têm nomes descritivos em português, definidos no contrato de colunas do fetcher; a coluna `Na fonte` traz a chave do JSON (com hífen, e as siglas em maiúsculas, como `UF-sigla`). Os códigos, que a fonte envia como número, viram texto.

| Coluna no lake | Na fonte | Tipo | Descrição | Unidade / códigos | Período |
|---|---|---|---|---|---|
| `codigo_municipio_ibge` | `municipio-id` | texto | Código IBGE do município, com sete dígitos (os seis do IBGE mais o dígito verificador). Chave da tabela e a de junção com as demais bases do IBGE. | — | — |
| `codigo_municipio_ibge_6_digitos` | — | texto | Código do município com seis dígitos: os seis primeiros do código de sete, sem o dígito verificador. É o que SIOPE, DATASUS e outras fontes usam. Acrescentada pelo conversor; a fonte não a publica. | — | — |
| `nome_municipio` | `municipio-nome` | texto | Nome do município, como a fonte publica. | — | — |
| `codigo_microrregiao` | `microrregiao-id` | texto | Código da microrregião geográfica, divisão anterior a 2017 que a API mantém, com cinco dígitos. Nulo no município criado depois dela. | — | — |
| `nome_microrregiao` | `microrregiao-nome` | texto | Nome da microrregião geográfica. Nulo onde o código é nulo. | — | — |
| `codigo_mesorregiao` | `mesorregiao-id` | texto | Código da mesorregião geográfica, divisão anterior a 2017, com quatro dígitos. Nulo onde a microrregião é nula. | — | — |
| `nome_mesorregiao` | `mesorregiao-nome` | texto | Nome da mesorregião geográfica. Nulo onde o código é nulo. | — | — |
| `codigo_regiao_imediata` | `regiao-imediata-id` | texto | Código da região geográfica imediata (divisão regional de 2017) do município, com seis dígitos; liga com o código da região intermediária. | — | — |
| `nome_regiao_imediata` | `regiao-imediata-nome` | texto | Nome da região geográfica imediata. | — | — |
| `codigo_regiao_intermediaria` | `regiao-intermediaria-id` | texto | Código da região geográfica intermediária que contém a região imediata, com quatro dígitos. | — | — |
| `nome_regiao_intermediaria` | `regiao-intermediaria-nome` | texto | Nome da região geográfica intermediária. | — | — |
| `codigo_uf` | `UF-id` | texto | Código IBGE da Unidade da Federação, com dois dígitos (11 a 53); são os dois primeiros dígitos do código do município. | — | — |
| `sigla_uf` | `UF-sigla` | texto | Sigla da Unidade da Federação, com duas letras maiúsculas. | — | — |
| `nome_uf` | `UF-nome` | texto | Nome da Unidade da Federação. | — | — |
| `codigo_regiao` | `regiao-id` | texto | Código da Grande Região do país, de 1 a 5. | — | — |
| `sigla_regiao` | `regiao-sigla` | texto | Sigla da Grande Região: N, NE, SE, S ou CO. | — | — |
| `nome_regiao` | `regiao-nome` | texto | Nome da Grande Região: Norte, Nordeste, Sudeste, Sul ou Centro-Oeste. | — | — |

## No lake

- Dataset `ibge-referencia/municipios`, sem partição: um Parquet (`municipios.parquet`) com a versão vigente do bruto (a de maior carimbo `@`). Uma versão nova do bruto reescreve o arquivo.
- Nenhuma chave do JSON é descartada.
- O Parquet é tipado (`quantilica.schema_version` 2): os nomes e os tipos das colunas vêm do contrato de colunas do fetcher (`contratos/<dataset>.columns.toml`), que também guarda a chave do JSON de cada coluna. Os códigos que a fonte envia como número viram texto, sem zeros acrescentados. Uma chave nova no JSON que o contrato não declara faz a conversão do arquivo falhar, com o nome da chave na mensagem.
- A única coluna que a fonte não traz é `codigo_municipio_ibge_6_digitos`, derivada dos seis primeiros dígitos de `codigo_municipio_ibge` e acrescentada pelo conversor.
- Nomes das colunas na versão anterior do lake (as da fonte em `snake_case` ASCII, como `uf_sigla`), para quem tem consumidor a migrar: `municipio_id` → `codigo_municipio_ibge`; `municipio_nome` → `nome_municipio`; `microrregiao_id` → `codigo_microrregiao`; `microrregiao_nome` → `nome_microrregiao`; `mesorregiao_id` → `codigo_mesorregiao`; `mesorregiao_nome` → `nome_mesorregiao`; `regiao_imediata_id` → `codigo_regiao_imediata`; `regiao_imediata_nome` → `nome_regiao_imediata`; `regiao_intermediaria_id` → `codigo_regiao_intermediaria`; `regiao_intermediaria_nome` → `nome_regiao_intermediaria`; `uf_id` → `codigo_uf`; `uf_sigla` → `sigla_uf`; `uf_nome` → `nome_uf`; `regiao_id` → `codigo_regiao`; `regiao_sigla` → `sigla_regiao`; `regiao_nome` → `nome_regiao`; `municipio_id_6` → `codigo_municipio_ibge_6_digitos`. A mudança de nomes e tipos exige reconstruir o lake da fonte a partir do bruto; `convert --force` por cima de um lake antigo misturaria colunas antigas e novas.
- Valores nulos da fonte continuam nulos.

## Cuidados de uso

- **Junte pelo código de 7 dígitos quando a outra base o tiver; pelo de 6, quando só tiver esse.** Não recalcule o dígito verificador a partir dos 6 dígitos: nove códigos oficiais têm dígito fora do algoritmo do IBGE (`2201919`, `2201988`, `2202251`, `2611533`, `3117836`, `3152131`, `4305871`, `5203939`, `5203962`), e o `quantilica.analytics.geo.mun_6_to_7` das versões anteriores à 0.20 do analytics devolve outro código para eles (a partir da 0.20 devolve o oficial das nove). A junção por `codigo_municipio_ibge_6_digitos` devolve sempre o de 7 correto, em qualquer versão. Conferido em 2026-12-09 nos 5.571 municípios (os códigos de 6 dígitos são únicos).
- **Outras tabelas de código municipal não são a do IBGE.** A Receita Federal (CNPJ) usa a sua própria tabela de municípios, de 4 dígitos, que não é o código IBGE; juntar com o IBGE exige uma tabela de equivalência.
- **Microrregião e mesorregião são a divisão antiga.** Para análises recentes use a região imediata e a intermediária; o município `5101837` tem as antigas nulas (veja acima).
- **A tabela é uma fotografia.** Município criado, extinto ou renomeado muda a próxima coleta, e o lake guarda só a versão vigente; as anteriores ficam no acervo bruto.
- Não há população nem PIB aqui. Use as tabelas do SIDRA (6579 e 5938) e junte pelo código de 7 dígitos.

## Exemplos

Municípios de cada região intermediária de São Paulo, com o código de 6 dígitos para juntar com bases do SUS.

```python
import duckdb

duckdb.sql("""
    SELECT nome_regiao_intermediaria, count(*) AS municipios
    FROM read_parquet('lake/ibge-referencia/municipios/*.parquet')
    WHERE sigla_uf = 'SP'
    GROUP BY 1
    ORDER BY 2 DESC
""").show()
```

## Referências

- API de localidades do IBGE: https://servicodados.ibge.gov.br/api/docs/localidades
- Divisão regional do Brasil em regiões geográficas imediatas e intermediárias (IBGE, 2017).
