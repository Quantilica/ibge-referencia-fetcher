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
  lake: {estado: convertido, particoes: [], chave: [id], colunas: 13}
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
| Chave | `id` |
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

Descrições conferidas contra a resposta de 2026-12-09. A fonte aninha classe, grupo, divisão e seção; o lake traz cada nível em colunas (`classe_*`, `grupo_*`, `divisao_*`, `secao_*`). As notas e as atividades continuam listas.

| Coluna no lake | Na fonte | Tipo | Descrição | Unidade / códigos | Período |
|---|---|---|---|---|---|
| `id` | `id` | texto | Código da subclasse da CNAE, 7 dígitos. Chave da tabela. | 7 dígitos; texto | todo |
| `descricao` | `descricao` | texto | Denominação da subclasse (em maiúsculas, como a fonte). | texto | todo |
| `observacoes` | `observacoes` | texto | Notas explicativas da subclasse (o que compreende e o que não compreende), um item por nota; os itens trazem quebras de linha. | lista de texto | todo |
| `atividades` | `atividades` | texto | Lista de atividades que a subclasse reúne, em maiúsculas. | lista de texto | todo |
| `classe_id` | `classe.id` | texto | Código da classe (5 dígitos) a que a subclasse pertence. | 5 dígitos; texto | todo |
| `classe_descricao` | `classe.descricao` | texto | Denominação da classe. | texto | todo |
| `classe_observacoes` | `classe.observacoes` | texto | Notas explicativas da classe. | lista de texto | todo |
| `grupo_id` | `classe.grupo.id` | texto | Código do grupo (3 dígitos). | 3 dígitos; texto | todo |
| `grupo_descricao` | `classe.grupo.descricao` | texto | Denominação do grupo. | texto | todo |
| `divisao_id` | `classe.grupo.divisao.id` | texto | Código da divisão (2 dígitos). | 2 dígitos; texto | todo |
| `divisao_descricao` | `classe.grupo.divisao.descricao` | texto | Denominação da divisão. | texto | todo |
| `secao_id` | `classe.grupo.divisao.secao.id` | texto | Letra da seção. | A a U | todo |
| `secao_descricao` | `classe.grupo.divisao.secao.descricao` | texto | Denominação da seção. | texto | todo |

## No lake

- Dataset `ibge-referencia/cnae-subclasses`, sem partição: um Parquet (`cnae-subclasses.parquet`) com a versão vigente do bruto.
- Nenhum campo do JSON é descartado. A hierarquia aninhada (`classe.grupo.divisao.secao`) é achatada em colunas com o prefixo do nível; as três listas (`observacoes`, `atividades`, `classe_observacoes`) ficam como listas de texto, sem quebrar em linhas. Lista ausente na fonte vira lista vazia.
- Todos os códigos são texto, e o código de 7 dígitos preserva zeros à esquerda quando houver. Não há coluna derivada.

## Cuidados de uso

- **Os códigos do cadastro de empresas costumam vir sem pontuação e com 7 dígitos**, como aqui (`4929902`); a CNAE impressa usa `4929-9/02`. Compare sempre sem pontuação.
- **As listas de notas trazem quebras de linha e travessões** (`\r\n`, ` - `); trate o texto antes de exibir.
- **A versão da CNAE não vem na resposta.** Se uma base antiga usa uma versão anterior da classificação, subclasses extintas ou renumeradas não aparecem aqui.
- **Seção e divisão repetem em todas as subclasses** que pertencem a elas; para a lista de seções use `SELECT DISTINCT secao_id, secao_descricao`.

## Exemplos

Subclasses por seção da CNAE.

```python
import duckdb

duckdb.sql("""
    SELECT secao_id, secao_descricao, count(*) AS subclasses
    FROM read_parquet('lake/ibge-referencia/cnae-subclasses/*.parquet')
    GROUP BY ALL
    ORDER BY secao_id
""").show()
```

## Referências

- API de classificações do IBGE (CNAE): https://servicodados.ibge.gov.br/api/docs/CNAE?versao=2
- Comissão Nacional de Classificação (CONCLA), IBGE.
