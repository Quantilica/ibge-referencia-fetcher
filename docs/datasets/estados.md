---
dataset:
  id: estados
  fonte: ibge-referencia
  titulo: "Unidades da Federação"
  resumo: "As 27 Unidades da Federação com código, sigla, nome e Grande Região."
  orgao: Instituto Brasileiro de Geografia e Estatística (IBGE)
  pagina_oficial: https://servicodados.ibge.gov.br/api/docs/localidades
  licenca: "Sem licença declarada pela API; dados abertos do IBGE. Cite o IBGE como fonte."
  periodicidade: "sem calendário fixo; a API reflete a base vigente, que muda quando o IBGE cria, extingue ou reclassifica localidades"
  cobertura: {inicio: 2026-12, fim: em-curso}
  unidade: "uma Unidade da Federação"
  granularidade: {espacial: "UF", temporal: "fotografia da base vigente na data da coleta"}
  formato_bruto: "JSON em UTF-8 (lista de objetos, `view=nivelado`: uma linha por localidade, chaves com hífen)"
  lake: {estado: convertido, particoes: [], chave: [uf_id], colunas: 6}
  dados_pessoais: nenhum
  eras: []
  revisado_em: 2026-12-09
  versao_fetcher: 0.1.0
---

# Unidades da Federação

## Resumo

As 27 Unidades da Federação (26 estados e o Distrito Federal) com o código de 2 dígitos, a sigla, o nome e a Grande Região. É a menor tabela do pacote e a dimensão de UF para juntar com as demais.

## Ficha técnica

<!-- gerado:ficha -->

| Campo | Valor |
|---|---|
| Dataset | `ibge-referencia/estados` |
| Órgão | Instituto Brasileiro de Geografia e Estatística (IBGE) |
| Página oficial | https://servicodados.ibge.gov.br/api/docs/localidades |
| Licença | Sem licença declarada pela API; dados abertos do IBGE. Cite o IBGE como fonte. |
| Periodicidade | sem calendário fixo; a API reflete a base vigente, que muda quando o IBGE cria, extingue ou reclassifica localidades |
| Cobertura | 2026-12 a em-curso |
| Unidade (uma linha) | uma Unidade da Federação |
| Granularidade | espacial: UF; temporal: fotografia da base vigente na data da coleta |
| Formato bruto | JSON em UTF-8 (lista de objetos, `view=nivelado`: uma linha por localidade, chaves com hífen) |
| Estado no lake | convertido |
| Partições | — |
| Chave | `uf_id` |
| Colunas | 6 |
| Unidades de medida | — |
| Dados pessoais | nenhum |
| Eras | nenhuma |
| Revisado em | 2026-12-09 |
| Versão do fetcher | 0.1.0 |

## Origem e coleta

- O fetcher baixa `https://servicodados.ibge.gov.br/api/v1/localidades/estados?view=nivelado`, um JSON de cerca de 3 KB.
- A API não informa `ETag` nem `Last-Modified` e recusa `HEAD` com 405. A política é `remote_only`: o conteúdo decide, por sha256.
- No bruto, o arquivo fica em `estados/estados@AAAAMMDD.json`, com a data da coleta.
- Antes de entrar no acervo, o JSON é conferido (lista não vazia, com as chaves de UF e região).
- Coletado e conferido em 2026-12-09.

## Conteúdo

- Unidade de análise: uma UF.
- Cobertura real em 2026-12-09: 27 UFs, nas 5 Grandes Regiões. O código de cada UF é o prefixo de 2 dígitos dos códigos de município, de região imediata e de região intermediária.

## Variáveis

Descrições conferidas contra a resposta de 2026-12-09. Os códigos, que a fonte envia como número, viram texto no lake.

| Coluna no lake | Na fonte | Tipo | Descrição | Unidade / códigos | Período |
|---|---|---|---|---|---|
| `uf_id` | `UF-id` | texto | Código da Unidade da Federação (2 dígitos). Chave da tabela. | 11 a 53; texto | todo |
| `uf_sigla` | `UF-sigla` | texto | Sigla da UF. | 27 siglas | todo |
| `uf_nome` | `UF-nome` | texto | Nome da UF. | texto | todo |
| `regiao_id` | `regiao-id` | texto | Código da Grande Região. | 1 a 5; texto | todo |
| `regiao_sigla` | `regiao-sigla` | texto | Sigla da Grande Região. | N, NE, SE, S, CO | todo |
| `regiao_nome` | `regiao-nome` | texto | Nome da Grande Região. | Norte, Nordeste, Sudeste, Sul, Centro-Oeste | todo |

## No lake

- Dataset `ibge-referencia/estados`, sem partição: um Parquet (`estados.parquet`) com a versão vigente do bruto.
- Nenhuma chave do JSON é descartada; os nomes viram `snake_case` ASCII e os códigos inteiros viram texto. Não há coluna derivada.

## Cuidados de uso

- A ordem das linhas é a da API (por código), sem significado.
- O código de UF é texto de 2 dígitos; ao juntar com bases que o guardam como número, compare como texto ou converta os dois lados.
- O catálogo do fetcher traz as 27 siglas e os códigos fixos para pedir as malhas por UF; um teste confere que coincidem com esta tabela (resposta gravada em 2026-12-09).

## Exemplos

UFs de cada Grande Região.

```python
import duckdb

duckdb.sql("""
    SELECT regiao_nome, list(uf_sigla ORDER BY uf_sigla) AS ufs
    FROM read_parquet('lake/ibge-referencia/estados/*.parquet')
    GROUP BY 1
    ORDER BY 1
""").show()
```

## Referências

- API de localidades do IBGE: https://servicodados.ibge.gov.br/api/docs/localidades
