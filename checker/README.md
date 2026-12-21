# SemOps Check for common queries

Use [`semops_check.py`](semops_check.py) to validate your common query runs and compute quality, model usage, and cost.

See [run examples](run_examples/README.md) for sample `config.json` and `answers.json` files for Q1 through Q8.

## 1. Save each run in two separate files

Save the run metadata in `config.json` and the query result in `answers.json`. Put them in a directory named after the run:

```text
your-repository/
└── runs/
    └── films/
        └── eval/
            └── Q1/
                └── Q1 reference/
                    ├── config.json
                    └── answers.json
```

Use the same `run_id` in `config.json`, in the directory name, and in `metadata.run_id` of every request to the gateway for that run. Use a unique run name across your repository and a consistent `group_id` across your runs.

## 2. Fill in `config.json`

Put the fields below directly in the JSON object. Include every **required** key, even when its value should be `null`. Omit **optional** keys when they do not apply.

| Field | Required? | Value |
|---|---|---|
| `group_id` | Yes | Your group's name or id, for example `"Team Unipd"`. |
| `domain` | Yes | `"films"` or `"games"`, matching the data and the directory. |
| `data_set` | Yes | `"dev"` or `"eval"`, matching the directory. |
| `query_set` | Yes | Set to `"common"`. |
| `query_id` | Yes | `"Q1"` through `"Q8"`, matching the directory. |
| `run_id` | Yes | The run name, unique within the repository, for example `"Q1 reference"`. |
| `is_reference` | Yes | Boolean. Use `true` for the reference plan and `false` for other plans. |
| `plan_params` | Yes | JSON object for parameters fixed by the plan, such as a fixed threshold, `top_k` or block size. Always include a non-empty descriptive string `tau` that identifies the text or evidence supplied to the model. |
| `run_details` | No | Free-form JSON object or `null`. Use it for values determined during execution, such as automatically calibrated cascade thresholds. |
| `reference_run_id` | Yes | To compute agreement with a reference, use the ID of an `is_reference: true` run for the same domain, data set, and query. Use `null` on reference runs and when there is no reference to compare against. |
| `source_run_id` | No | String or `null`. If this run reuses another run's decisions, give that run's ID. It must exist in the same repository, domain, and data set. Set this field when the gateway log has no calls for the run because it reuses earlier decisions. |
| `engine` | Yes | Engine name and version as a string, for example `"Oxigraph 0.5.11"`. |
| `model_oracle` | Yes | Name of the oracle model as used by the gateway. |
| `model_proxy` | Yes | One proxy model name or an array of names as used by the gateway. Use `null` or `[]` when the plan has no proxy. |
| `language_expression` | Yes | The exact natural-language expression sent to the model. Q3 and Q8 use the Q1 expression. |
| `labels` | Yes | For classification, provide the non-empty array of label strings sent to the model. Use `null` for other query types. |
| `n_input_bindings` | Yes | Integer of at least 1. Record the input size after query and sample restrictions. For joins, count left inputs times right inputs before blocking. For Q3, count the inputs that meet the structural restriction in both orders. |
| `sample` | Yes | `null` for a full run. For a sampled run, use `{"method": "your sampling method", "inputs": ["Q42", "Q123"]}`. List the sampled entities, or the sampled left entities for a join. |
| `shipped` | Yes | Boolean. Use `true` for the run chosen to represent your group. Select at most one per domain, data set, and query. |
| `wallclock_s` | Yes | Nonnegative number of seconds of wall time for the whole run. |

Example `config.json` for the directory above:

```json
{
  "group_id": "Team Unipd",
  "domain": "films",
  "data_set": "eval",
  "query_set": "common",
  "query_id": "Q1",
  "run_id": "Q1 reference",
  "is_reference": true,
  "plan_params": {
    "tau": "Title, screened description, and Wikipedia lead"
  },
  "reference_run_id": null,
  "engine": "Oxigraph 0.5.11",
  "model_oracle": "gemini-3.5-flash",
  "model_proxy": null,
  "language_expression": "the film deals with the Second World War",
  "labels": null,
  "n_input_bindings": 4000,
  "sample": null,
  "shipped": true,
  "wallclock_s": 270
}
```

## 3. Save the answers and supporting files

Export `answers.json` in SPARQL 1.1 Query Results JSON format. Variable names are up to you. The checker uses the order in `head.vars`. Use Wikidata IRIs or literal Q-IDs for entity bindings. An unbound variable is omitted from its solution.

| Query type | Variables, in order | What to include |
|---|---|---|
| Q1, Q2, Q3 | entity | One row per entity accepted by the filter. |
| Q4 | entity, label | One row per input entity. Use the Wikidata item or English name of the predicted label. Leave it unbound when there is no prediction. |
| Q5 | entity, value | One row per input entity. Leave the value unbound when extraction is unresolved. |
| Q6, Q7 | left, right | One row per accepted pair. |
| Q8 | group, count | One row per decade of first release, with a nonnegative integer count. |

An `answers.json` file with one illustrative Q1 binding:

```json
{
  "head": { "vars": ["film"] },
  "results": {
    "bindings": [
      { "film": { "type": "uri", "value": "http://www.wikidata.org/entity/Q16403" } }
    ]
  }
}
```

- **`candidates.json`** is required for every Q7-type run and optional for Q6 plans that use blocking. Put it next to `answers.json` and list the pairs kept by blocking in the same SPARQL JSON format, with the left entity first.
- **`oracle_check.json`** is optional for join runs. Put it next to `answers.json` and use an array of records such as `{"left": "Q42", "right": "Q123", "answer": true}`. Each record gives the oracle's decision for a sampled output pair. The checker calculates agreement from the records you provide.

## 4. Run the checker

From your repository root, run the checker directly with Python. Substitute the paths on your machine:

```bash
python3 /path/to/checker/semops_check.py . \
  --gateway-log /path/to/gateway/data/calls.jsonl \
  --prices /path/to/official-prices.json \
  --data films=/path/to/films
```

| Argument | When to use it |
|---|---|
| `.` | The current directory, which should be your repository root. |
| `--gateway-log <file>` | Required for the two-file format. Use the JSONL log configured by your gateway. |
| `--prices <file>` | Required. Pass the absolute path to the official JSON price list. |
| `--data <domain>=<directory>` | Pass the released data package. For games, use `--data games=/path/to/games`. The checker reads the package's ground truth to score your answers. |

The checker prints diagnostics and one summary line for each usable run. It writes usage, cost, and quality metrics to `results.json` in your repository. The checker reads parse retries directly from the gateway log.

Exit code `0` means the checker reported no errors. Exit code `1` means it reported errors in the checked material. Exit code `2` means the command or its inputs were invalid. Review the warnings as well as the exit code.
