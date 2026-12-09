# Query Pool Generator

Build a query-specific graph and ground truth from a JSON specification and two input files: `graph.nt` and `hidden.nt`.

## Install and run

Python 3.11+ and Bash are required. From this directory:

```sh
./pool.sh install
./pool.sh validate examples
./pool.sh stats examples/g01-Q1.json data/dev
./pool.sh build examples data/dev --out output-v1
```

If `python3` is older than 3.11, select a newer interpreter when installing, for example `PYTHON=python3.12 ./pool.sh install`. Run `./pool.sh help` for command syntax.

| Command | What it does |
| --- | --- |
| `validate <specs>` | Checks enabled JSON files and SPARQL syntax; does not read the data. |
| `stats <specs> <data-dir>` | Evaluates the queries and prints statistics without writing files. |
| `build <specs> <data-dir> --out <new-dir>` | Creates one package per enabled query and input split. |

`<specs>` can be one JSON file or a directory of JSON files. Set `"enabled": true` on the versions to process. Disabled files are skipped, including during validation. Two enabled files cannot have the same `query_id`.

The data directory is required for `stats` and `build`, and is absent from `validate`. You can pass a split directory containing both NT files, such as this repository's `data/dev` or the full release's `data/films/dev`. To process both domains and splits from the full release, pass its `data` root; the tool looks under `data/<domain>/dev` and `data/<domain>/eval` according to each JSON file's `domain`.

Use a new output directory for every build. It must not already exist or be inside the input data directory. Input files are left unchanged.

## Write a specification

Copy a matching file from [`examples/`](examples/README.md) into your own directory and edit it. The examples are for `films`; change the queries and values as well as `domain` when working with `games`. The exact JSON rules are in [`query.schema.json`](query.schema.json). Q5 is not supported.

Every enabled file needs `enabled`, `query_id`, `domain`, `query_type`, `question`, `language_expression`, `ground_truth_query`, `ground_truth_properties`, and `hidden_properties`. `query_id` can be any non-empty name that is unique among enabled files; it must not contain path separators because it is used as an output directory name. `query_type` is selected separately from the supported types. `ground_truth_properties` and `hidden_properties` must refer to Wikidata properties in the input graph (for example, `P136`); `hidden_properties` must include every property in `ground_truth_properties`.

| Type | Variables selected by `ground_truth_query` | Other required fields |
| --- | --- | --- |
| Q1, Q2 | `?entity` | `direct_query`, selecting `?entity` |
| Q3 | `?entity` | `direct_query` and `restriction_query`, both selecting `?entity` |
| Q4 | `?entity ?label` | `labels` (5–8 names), `label_ids` (name to Q-ID) |
| Q6, Q7 | `?left ?right` | None |
| Q8 | `?entity ?group` | `grouping_query`, selecting `?entity ?group` |

The variable names and order must match the table. Q4's `?label` must be one of the declared names as a literal. Q8's `grouping_query` must assign exactly one numeric decade to every original `main` entity and remain valid after hiding properties. Q1–Q3 direct answers must be a subset of the ground-truth answers. The tool defines the `wd:`, `wdt:`, `ex:`, `xsd:`, `rdfs:`, and `schema:` prefixes for these SPARQL queries.

For two or more ground-truth properties, add `"ground_truth_property_operator": "AND"` or `"OR"`; one property defaults to AND. Use joined SPARQL patterns for AND or `UNION` for OR. The SPARQL query defines which answers are true; the operator controls whether an input has enough property evidence to be evaluated. With OR, a proven positive can have only one listed property, while a negative needs them all. List the direct properties of the input entity (`?left` for joins), not properties of intermediate hierarchy nodes.

**New Q6/Q7 option (not yet included in `student_manual.pdf`):** `left_set_query` and `right_set_query` can select the candidate entities on either side of the join. Each is optional, must select `?entity`, and must return the same nonempty set before and after properties are hidden. If omitted, the query type uses its original `q6_left`/`q6_right` or `q7_left`/`q7_right` set for that side, so existing specifications work unchanged. The generated `graph.nt` writes the right candidates as `q6_right` or `q7_right` memberships and the left candidates that pass property coverage as `q6_left` or `q7_left` memberships. For a self-join over the `main` entities, add:

```json
"left_set_query": "SELECT DISTINCT ?entity WHERE { ?entity ex:inSet ex:set-main . }",
"right_set_query": "SELECT DISTINCT ?entity WHERE { ?entity ex:inSet ex:set-main . }"
```

The Q6/Q7 `ground_truth_query` must return only pairs from the selected candidates. All candidate pairs, including `(x, x)` in a self-join, are part of the evaluation universe; pairs absent from the ground truth are negatives. Property coverage still filters only the left candidates, so a query that needs a property on the right may have incomplete negative labels. On Q7 `eval`, omitting `left_set_query` keeps the original `pool_q7_left` subset. Supplying `left_set_query` makes all selected left candidates eligible for that pool, after property coverage filtering; no extra pool query is required.

## Read the output

For `g01-Q1` on `data/dev`, the build writes `output-v1/graphs/films/dev/g01-Q1/`:

| File | Contents |
| --- | --- |
| `graph.nt` | Graph with the selected properties hidden. |
| `hidden.nt` | The removed property triples. |
| `gt/q1.csv` | Ground truth for each evaluable input, including negatives. `direct` and `path` are 0/1 flags. |
| `sets.csv` | All set memberships in the resulting graph; Q1 uses `main`. |
| `statistics.json` | Counts, property coverage, positive rate, and warnings. |

Other query types write `gt/q2.csv`, `gt/q3.csv`, `gt/q4.csv`, `gt/q6.csv`, `gt/q7.csv`, or `gt/q8.csv`. Keep `hidden.nt` and `gt/` separate from any solver that should see only the masked `graph.nt`.

The tool merges the two input NT files when computing ground truth, removes any precomputed `ex:tau` triples, and then hides the declared properties. In statistics, `ground_truth_property_coverage` reports each property's presence among the original candidate inputs. The fraction of inputs retained for evaluation is `n_main / n_main_original`, or `n_left / n_left_original` for Q6 and Q7. `positive_rate` uses the evaluable inputs (or pairs) as its denominator; it is `null` for Q4.

## Export and install

Run `./pool.sh bundle` to create `query-pool-generator.tar.gz`, or pass another archive name. The archive contains the script, schema, requirements, examples, and `student_manual.pdf`, but not the data. After extracting it elsewhere, run `./pool.sh install` there.
