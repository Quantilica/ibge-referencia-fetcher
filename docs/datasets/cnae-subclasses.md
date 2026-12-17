---
dataset:
  id: cnae-subclasses
  fonte: ibge-referencia
  titulo: "Subclasses da CNAE"
  resumo: "As subclasses da Classificação Nacional de Atividades Econômicas com a hierarquia até a seção, as notas explicativas e as atividades de cada uma."
  orgao: Instituto Brasileiro de Geografia e Estatística (IBGE)
  pagina_oficial: https://servicodados.ibge.gov.br/api/docs/CNAE?versao=2
  licenca: "Sem licença declarada pela API; dados abertos do IBGE. Cite o IBGE como fonte."
  periodicidade: "sem calendário fixo; a API reflete a base vigente, que muda quando o IBGE cria, extingue ou reclassifica localidades"
  cobertura: {inicio: 2026-12, fim: em-curso}
  unidade: "uma subclasse da CNAE"
  granularidade: {espacial: "não se aplica (classificação de atividades)", temporal: "fotografia da base vigente na data da coleta"}
  formato_bruto: "JSON em UTF-8 (lista de objetos com a hierarquia aninhada: classe, grupo, divisão e seção; listas de notas e de atividades)"
  lake: {estado: convertido, particoes: [], chave: [codigo_subclasse], colunas: 13}
  dados_pessoais: nenhum
  eras: []
  revisado_em: 2026-12-09
  versao_fetcher: 0.1.0
---

# Subclasses da CNAE

## Resumo

Tabela da CNAE no nível mais detalhado (subclasse, 7 dígitos), com a classe, o grupo, a divisão e a seção a que cada subclasse pertence, as notas explicativas e a lista de atividades. É a classificação que as demais bases usam para o código de atividade econômica (por exemplo, o CNAE fiscal do cadastro de empresas).

## Ficha técnica

<!-- gerado:ficha -->

| Campo | Valor |
|---|---|
| Dataset | `ibge-referencia/cnae-subclasses` |
| Órgão | Instituto Brasileiro de Geografia e Estatística (IBGE) |
| Página oficial | https://servicodados.ibge.gov.br/api/docs/CNAE?versao=2 |
| Licença | Sem licença declarada pela API; dados abertos do IBGE. Cite o IBGE como fonte. |
| Periodicidade | sem calendário fixo; a API reflete a base vigente, que muda quando o IBGE cria, extingue ou reclassifica localidades |
| Cobertura | 2026-12 a em-curso |
| Unidade (uma linha) | uma subclasse da CNAE |
| Granularidade | espacial: não se aplica (classificação de atividades); temporal: fotografia da base vigente na data da coleta |
| Formato bruto | JSON em UTF-8 (lista de objetos com a hierarquia aninhada: classe, grupo, divisão e seção; listas de notas e de atividades) |
| Estado no lake | convertido |
| Partições | — |
| Chave | `codigo_subclasse` |
| Colunas | 13 |
| Unidades de medida | — |
| Dados pessoais | nenhum |
| Eras | nenhuma |
| Revisado em | 2026-12-09 |
| Versão do fetcher | 0.1.0 |

## Origem e coleta

- O fetcher baixa `https://servicodados.ibge.gov.br/api/v2/cnae/subclasses`, um JSON de cerca de 3,6 MB, da API de classificações da CONCLA (Comissão Nacional de Classificação).
- A API não informa `ETag` nem `Last-Modified`. A política é `remote_only`: o conteúdo decide, por sha256.
- No bruto, o arquivo fica em `cnae-subclasses/cnae-subclasses@AAAAMMDD.json`, com a data da coleta.
- Antes de entrar no acervo, o JSON é conferido (lista não vazia, com código, descrição e classe em cada item).
- A API não informa a versão da CNAE. Outras classificações da CONCLA ficam fora deste dataset.
- Coletado e conferido em 2026-12-09.

## Conteúdo

- Unidade de análise: uma subclasse da CNAE.
- Cobertura real em 2026-12-09: 1.332 subclasses, 671 classes, 283 grupos, 87 divisões e 21 seções.
- Toda subclasse tem ao menos uma nota e uma atividade; a de mais atividades tem 502.

## Variáveis

Descrições conferidas contra a resposta de 2026-12-09. A fonte aninha classe, grupo, divisão e seção; o lake traz cada nível em colunas (`codigo_classe`, `codigo_grupo`, `codigo_divisao`, `codigo_secao` e as descrições). A coluna `Na fonte` traz o caminho da chave no JSON (`classe.grupo.id`). As notas e as atividades, que a fonte envia como listas, ficam como texto JSON (a coluna termina em `_json`): o contrato de colunas ainda não tem tipo de lista.

| Coluna no lake | Na fonte | Tipo | Descrição | Unidade / códigos | Período |
|---|---|---|---|---|---|
| `codigo_subclasse` | `id` | texto | Código da subclasse da CNAE, com sete dígitos, sem máscara (o código fiscal do estabelecimento, como 4929902). Chave da tabela. | — | — |
| `descricao_subclasse` | `descricao` | texto | Denominação da subclasse, como a CONCLA publica (em maiúsculas). | — | — |
| `observacoes_subclasse_json` | `observacoes` | texto | Notas explicativas da subclasse (o que compreende e o que não compreende), como uma lista JSON de textos; lista vazia (`[]`) quando não há. Os textos podem ter quebras de linha. | — | — |
| `atividades_subclasse_json` | `atividades` | texto | Atividades que a CONCLA associa à subclasse, como uma lista JSON de textos; lista vazia (`[]`) quando não há. | — | — |
| `codigo_classe` | `classe.id` | texto | Código da classe da CNAE, com cinco dígitos, sem máscara. | — | — |
| `descricao_classe` | `classe.descricao` | texto | Denominação da classe. | — | — |
| `observacoes_classe_json` | `classe.observacoes` | texto | Notas explicativas da classe, como uma lista JSON de textos; lista vazia (`[]`) quando não há. Repetem-se em todas as subclasses da mesma classe. | — | — |
| `codigo_grupo` | `classe.grupo.id` | texto | Código do grupo da CNAE, com três dígitos, sem máscara. | — | — |
| `descricao_grupo` | `classe.grupo.descricao` | texto | Denominação do grupo. | — | — |
| `codigo_divisao` | `classe.grupo.divisao.id` | texto | Código da divisão da CNAE, com dois dígitos, sem máscara. | — | — |
| `descricao_divisao` | `classe.grupo.divisao.descricao` | texto | Denominação da divisão. | — | — |
| `codigo_secao` | `classe.grupo.divisao.secao.id` | texto | Código da seção da CNAE, uma letra de A a U. | — | — |
| `descricao_secao` | `classe.grupo.divisao.secao.descricao` | texto | Denominação da seção. | — | — |

## No lake

- Dataset `ibge-referencia/cnae-subclasses`, sem partição: um Parquet (`cnae-subclasses.parquet`) com a versão vigente do bruto.
- Nenhum campo do JSON é descartado. A hierarquia aninhada (`classe.grupo.divisao.secao`) é achatada em colunas, uma por nível, e a chave de cada uma no JSON está na coluna `Na fonte`.
- As três listas da fonte (`observacoes`, `atividades` e `classe.observacoes`) viram **texto JSON** (`["texto 1","texto 2"]`, sem escapes de acento); lista ausente ou nula na fonte vira `[]`. Na conferência do lake antigo contra o novo, só estas três colunas diferem, **por desenho** (lista do Parquet → texto JSON); o conteúdo é o mesmo, e `json.loads` do texto novo devolve exatamente a lista antiga nas 1.332 subclasses. Leia com `json_array_length` e `json_extract_string` no DuckDB ou `str.json_decode` no Polars.
- O Parquet é tipado (`quantilica.schema_version` 2): os nomes e os tipos das colunas vêm do contrato de colunas do fetcher (`contratos/cnae-subclasses.columns.toml`). Todos os códigos são texto, sem zeros acrescentados. Uma chave nova no JSON que o contrato não declara faz a conversão falhar, com o nome da chave na mensagem. Não há coluna derivada.
- Nomes das colunas na versão anterior do lake, para quem tem consumidor a migrar: `id` → `codigo_subclasse`; `descricao` → `descricao_subclasse`; `observacoes` → `observacoes_subclasse_json`; `atividades` → `atividades_subclasse_json`; `classe_id` → `codigo_classe`; `classe_descricao` → `descricao_classe`; `classe_observacoes` → `observacoes_classe_json`; `grupo_id` → `codigo_grupo`; `grupo_descricao` → `descricao_grupo`; `divisao_id` → `codigo_divisao`; `divisao_descricao` → `descricao_divisao`; `secao_id` → `codigo_secao`; `secao_descricao` → `descricao_secao`. As três listas (`observacoes`, `atividades`, `classe_observacoes`) eram listas de texto e agora são texto JSON. A mudança exige reconstruir o lake da fonte a partir do bruto; `convert --force` por cima de um lake antigo misturaria colunas antigas e novas.

## Cuidados de uso

- **Os códigos do cadastro de empresas costumam vir sem pontuação e com 7 dígitos**, como aqui (`4929902`); a CNAE impressa usa `4929-9/02`. Compare sempre sem pontuação.
- **As listas de notas trazem quebras de linha e travessões** (`\r\n`, ` - `); trate o texto antes de exibir.
- **A versão da CNAE não vem na resposta.** Se uma base antiga usa uma versão anterior da classificação, subclasses extintas ou renumeradas não aparecem aqui.
- **Seção e divisão repetem em todas as subclasses** que pertencem a elas; para a lista de seções use `SELECT DISTINCT codigo_secao, descricao_secao`.

## Exemplos

Subclasses por seção da CNAE.

```python
import duckdb

duckdb.sql("""
    SELECT codigo_secao, descricao_secao, count(*) AS subclasses
    FROM read_parquet('lake/ibge-referencia/cnae-subclasses/*.parquet')
    GROUP BY ALL
    ORDER BY codigo_secao
""").show()
```

Subclasses com mais atividades, lendo a lista JSON.

```python
import duckdb

duckdb.sql("""
    SELECT codigo_subclasse, descricao_subclasse,
           json_array_length(atividades_subclasse_json) AS atividades
    FROM read_parquet('lake/ibge-referencia/cnae-subclasses/*.parquet')
    ORDER BY atividades DESC
    LIMIT 5
""").show()
```

## Referências

- API de classificações do IBGE (CNAE): https://servicodados.ibge.gov.br/api/docs/CNAE?versao=2
- Comissão Nacional de Classificação (CONCLA), IBGE.
