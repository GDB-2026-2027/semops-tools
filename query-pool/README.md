# Semantic Operators — Query Pool

Graph Databases — University of Padua — A.Y. 2026/2027

The query pool contains **42 queries across eight graph packages** (20 film queries and 22 video game queries). It is based on the queries proposed by the groups and uses the same semantic operators and evaluation framework as the common queries.

## Available packages

| Archive | Main topics | Query IDs | Total |
|---|---|---|---:|
| `films_genre.zip` | Film genres, shared fiction subgenres | g02-Q1, g02-Q3, g02-Q4, g02-Q6, g02-Q7, g02-Q8; g04-Q1, g04-Q3, g04-Q4, g04-Q8 | 10 |
| `films_topic.zip` | Violence, serial killers, organized crime, film topics | g02-Q2; g03-Q1, g03-Q3, g03-Q4, g03-Q8; g04-Q2 | 6 |
| `films_language.zip` | Shared original language of films and novels | g03-Q6, g03-Q7 | 2 |
| `films_adaptation_country.zip` | Novel adaptations with a shared country of origin | g04-Q6, g04-Q7 | 2 |
| `games_genre.zip` | Game genres, structural restrictions, shared gameplay genres, counts | g05-Q1, g05-Q2, g05-Q3, g05-Q4, g05-Q8; g06-Q1, g06-Q3, g06-Q4, g06-Q6, g06-Q7, g06-Q8; g07-Q3, g07-Q8; g08-Q3, g08-Q4 | 15 |
| `games_series.zip` | Series membership with a PlayStation or release-year condition | g05-Q6, g05-Q7; g07-Q6, g07-Q7 | 4 |
| `games_rating.zip` | ESRB age ratings | g07-Q4 | 1 |
| `games_genre_publisher.zip` | Shared gameplay genre and publisher | g08-Q6, g08-Q7 | 2 |
| **Total** | | | **42** |

Query IDs retain the prefix of the group that originally proposed them (e.g., `g05-Q1`). They do not identify the group executing the query.

## Query types

| Type | Task | Available |
|---|---|---:|
| Q1 | Frequent semantic filter | 5 |
| Q2 | Rare semantic filter | 3 |
| Q3 | Structural restriction and semantic filter | 7 |
| Q4 | Closed-label semantic classification | 7 |
| Q6 | Small semantic join | 7 |
| Q7 | Large semantic join with blocking | 7 |
| Q8 | Semantic filter and aggregation | 6 |

## Query statistics

The tables summarize the full dev and eval input sets and the official ground truths. They are intended to help you select queries and estimate workload; they are not estimates of actual LLM calls. Percentages are rounded to two decimal places.

### Semantic filters (Q1–Q3)

Selectivity = positive entities / input entities. For Q3, inputs are counted **after** the structural restriction; positives use the official path-based ground truth.

| Query | Topic | Dev inputs | Dev positives | Dev selectivity | Eval inputs | Eval positives | Eval selectivity |
|---|---|---:|---:|---:|---:|---:|---:|
| g02-Q1 | Action films | 966 | 179 | 18.53% | 3,700 | 489 | 13.22% |
| g03-Q1 | Violence | 1,000 | 250 | 25.00% | 3,750 | 938 | 25.01% |
| g04-Q1 | Crime films | 966 | 126 | 13.04% | 3,700 | 370 | 10.00% |
| g05-Q1 | Adventure games | 984 | 139 | 14.13% | 3,500 | 721 | 20.60% |
| g06-Q1 | Sports games | 984 | 181 | 18.39% | 3,500 | 350 | 10.00% |
| g02-Q2 | Serial killers | 1,000 | 20 | 2.00% | 3,750 | 75 | 2.00% |
| g04-Q2 | Organized crime | 1,000 | 25 | 2.50% | 3,750 | 75 | 2.00% |
| g05-Q2 | Real-time strategy | 984 | 29 | 2.95% | 3,500 | 84 | 2.40% |
| g02-Q3 | Award-winning films / action | 159 | 36 | 22.64% | 524 | 43 | 8.21% |
| g03-Q3 | US director / violence | 387 | 105 | 27.13% | 1,455 | 376 | 25.84% |
| g04-Q3 | US films / crime | 568 | 79 | 13.91% | 1,997 | 247 | 12.37% |
| g05-Q3 | UK, French or German publishers / adventure | 159 | 29 | 18.24% | 456 | 111 | 24.34% |
| g06-Q3 | Nintendo platforms / sports | 358 | 79 | 22.07% | 1,349 | 148 | 10.97% |
| g07-Q3 | European developers / adventure | 232 | 40 | 17.24% | 680 | 176 | 25.88% |
| g08-Q3 | Multiplayer / sports | 342 | 112 | 32.75% | 1,137 | 227 | 19.96% |

### Classification (Q4)

Every input has at least one admissible ground-truth label. Multi-label % is the share of input entities with more than one admissible label; only one predicted label is required.

| Query | Topic | Classes | Dev inputs | Dev multi-label % | Eval inputs | Eval multi-label % |
|---|---|---:|---:|---:|---:|---:|
| g02-Q4 | Film genres | 8 | 380 | 27.11% | 1,040 | 24.90% |
| g03-Q4 | Film topics | 5 | 135 | 3.70% | 365 | 1.37% |
| g04-Q4 | Film genres | 6 | 343 | 23.62% | 960 | 21.15% |
| g05-Q4 | Game genres | 6 | 369 | 8.94% | 999 | 9.61% |
| g06-Q4 | Gameplay genres | 6 | 533 | 7.13% | 1,779 | 9.16% |
| g07-Q4 | ESRB ratings | 4 | 497 | 0.40% | 1,671 | 0.84% |
| g08-Q4 | Game genres | 5 | 224 | 6.70% | 842 | 6.18% |

### Semantic joins (Q6–Q7)

Density = positive pairs / input pairs. Input pairs are the Cartesian product of the indicated left and right sets, before blocking. For Q7, top-10 blocking limits the reference plan to at most ten candidates per left entity.

| Query | Topic | Dev left × right (pairs) | Dev positives (density) | Eval left × right (pairs) | Eval positives (density) |
|---|---|---:|---:|---:|---:|
| g02-Q6 | Shared fiction subgenre | 50 × 100 (5,000) | 372 (7.44%) | 50 × 100 (5,000) | 373 (7.46%) |
| g03-Q6 | Shared original language | 50 × 100 (5,000) | 370 (7.40%) | 50 × 100 (5,000) | 372 (7.44%) |
| g04-Q6 | Adaptation and shared country | 50 × 100 (5,000) | 50 (1.00%) | 50 × 100 (5,000) | 50 (1.00%) |
| g05-Q6 | Series membership and PlayStation | 50 × 100 (5,000) | 24 (0.48%) | 50 × 100 (5,000) | 24 (0.48%) |
| g06-Q6 | Shared gameplay genre | 50 × 86 (4,300) | 322 (7.49%) | 50 × 100 (5,000) | 374 (7.48%) |
| g07-Q6 | Series membership and release before 2010 | 50 × 100 (5,000) | 25 (0.50%) | 50 × 100 (5,000) | 25 (0.50%) |
| g08-Q6 | Shared gameplay genre and publisher | 50 × 48 (2,400) | 55 (2.29%) | 50 × 77 (3,850) | 96 (2.49%) |
| g02-Q7 | Shared fiction subgenre | 200 × 219 (43,800) | 433 (0.99%) | 360 × 492 (177,120) | 2,610 (1.47%) |
| g03-Q7 | Shared original language | 200 × 436 (87,200) | 880 (1.01%) | 400 × 970 (388,000) | 1,940 (0.50%) |
| g04-Q7 | Adaptation and shared country | 112 × 405 (45,360) | 113 (0.25%) | 246 × 817 (200,982) | 248 (0.12%) |
| g05-Q7 | Series membership and PlayStation | 200 × 300 (60,000) | 83 (0.14%) | 400 × 500 (200,000) | 200 (0.10%) |
| g06-Q7 | Shared gameplay genre | 200 × 173 (34,600) | 452 (1.31%) | 400 × 329 (131,600) | 1,970 (1.50%) |
| g07-Q7 | Series membership and release before 2010 | 200 × 300 (60,000) | 133 (0.22%) | 400 × 500 (200,000) | 202 (0.10%) |
| g08-Q7 | Shared gameplay genre and publisher | 200 × 97 (19,400) | 234 (1.21%) | 400 × 154 (61,600) | 615 (1.00%) |

### Aggregation (Q8)

Positive entities are distinct entities that contribute to at least one ground-truth group. Groups are shown as positive / total (including groups with zero positives, derived from visible data). A game on multiple platforms may contribute to several groups, so entity–group contributions are not used to compute selectivity.

| Query | Topic | Dev inputs | Dev positive entities (%) | Dev groups | Eval inputs | Eval positive entities (%) | Eval groups |
|---|---|---:|---:|---:|---:|---:|---:|
| g02-Q8 | Action films by decade | 966 | 179 (18.53%) | 10 / 13 | 3,700 | 489 (13.22%) | 12 / 13 |
| g03-Q8 | Violence by decade | 1,000 | 250 (25.00%) | 10 / 13 | 3,750 | 938 (25.01%) | 12 / 13 |
| g04-Q8 | Crime films by decade | 966 | 126 (13.04%) | 12 / 13 | 3,700 | 370 (10.00%) | 11 / 13 |
| g05-Q8 | Adventure games by platform | 984 | 139 (14.13%) | 69 / 117 | 3,500 | 718 (20.51%) | 92 / 203 |
| g06-Q8 | Sports games by decade | 984 | 181 (18.39%) | 6 / 6 | 3,500 | 350 (10.00%) | 6 / 8 |
| g07-Q8 | Adventure games by decade | 984 | 139 (14.13%) | 5 / 6 | 3,500 | 721 (20.60%) | 5 / 8 |

Note: in eval, g05-Q1 has 721 positive games, but only 718 contribute to g05-Q8 because three have no visible platform annotation.

## How to use the packages

Each ZIP is self-contained and includes:

- `README.md`: query descriptions, input sets, dev/eval cardinalities and classification labels where applicable.
- `dev/` and `eval/`: graph data, entity and set tables, and ground truth CSVs (`gt/`).
- `queries/`: SPARQL and Cypher reference templates, Cypher parameters and setup instructions (`queries/README.md`).
- `tools/`: loaders for Oxigraph and Neo4j.

Extract the package corresponding to the query you want to run. Use the specified input sets and the published language expression and labels. Adapt the reference templates to your existing semantic operators, textualization and execution plans. Keep each graph and split separate.

**Use only visible data for query execution and textualization. Ground truths and hidden statements are for evaluation only and must not be used by the semantic operators.**

## Differences from the common queries

- The pool supports multiple queries of the same type; Q5 is not included.
- Use the actual query-specific sets in each package, not the old `pool_main` or `pool_q7_left` subsets. Set sizes vary by query and graph. Declare any sampling using the original run-file convention.
- Q4 uses dedicated input sets and query-specific labels. Return one label per entity.
- Q7 uses larger join sets and blocking; the reference templates use top-10 blocking.
- Q8 may run independently or reuse the indicated Q1. Grouping is by decade, except for g05-Q8, which groups by platform.

## Evaluation and run files

Use the separate pool checker (`semops_check_pool.py` and `queries.json`) and its README. Keep pool runs separate from common runs, and include the graph name and full query ID in each configuration. The original answer format, effectiveness metrics and gateway pricing conventions still apply.

For exact query definitions, input sets, sizes and execution instructions, refer to the README inside the corresponding graph package.
