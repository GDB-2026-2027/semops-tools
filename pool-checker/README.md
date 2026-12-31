# Semantic Operators — Pool Checker

Graph Databases — University of Padua — A.Y. 2026/2027

This checker evaluates runs for the new pool of 42 queries across eight graph variants. Continue using the original `semops_check.py` for common queries.

No external Python dependencies are required. Keep `queries.json` next to `semops_check_pool.py`.

## 1. Run configuration

The original run format and evaluation metrics remain unchanged, with the following differences:

- Add the `graph` field (e.g., `games_genre`).
- Use the exact published `query_id` (e.g., `g05-Q1`). The prefix identifies the group that originally proposed the query, not the group executing it.
- Set `query_set` to `"pool"` or omit it.
- Use the published language expression and, for Q4, the published classification labels.
- Use the input sets specified in the graph package. 

All run IDs must be unique, including those used for common queries.

### Example `config.json`

```json
{
  "group_id": "My Group",
  "domain": "games",
  "graph": "games_genre",
  "data_set": "eval",
  "query_id": "g05-Q1",
  "run_id": "pool-g05-Q1-eval-ref",
  "is_reference": true,
  "plan_params": {
    "tau": "label + screened description + lead"
  },
  "reference_run_id": null,
  "source_run_id": null,
  "engine": "oxigraph",
  "model_oracle": "MODEL_FROM_OFFICIAL_PRICE_LIST",
  "model_proxy": null,
  "language_expression": "the game is an adventure game",
  "labels": null,
  "n_input_bindings": 3500,
  "sample": null,
  "shipped": true,
  "wallclock_s": 12.5
}
```

Replace the illustrative values with your actual run metadata.

## 2. Directory structure

Keep common and pool runs separate.

```text
repo/
├── runs/                     # Common runs
└── pool/
    └── runs/
        └── games_genre/
            └── eval/
                └── g05-Q1/
                    └── pool-g05-Q1-eval-ref/
                        ├── config.json
                        └── answers.json
```

Use the original SPARQL Results JSON format for `answers.json`. Q7 also requires `candidates.json`.

## 3. Running the checker

Extract the required graph packages and run:

```bash
python semops_check_pool.py ./pool \
    --data games_genre=./data/games_genre \
    --gateway-log /path/to/calls.jsonl \
    --prices /absolute/path/prices.json
```

If your runs involve multiple graph variants, provide all the corresponding packages:

```bash
python semops_check_pool.py ./pool \
    --data games_genre=./data/games_genre \
           games_series=./data/games_series \
    --gateway-log /path/to/calls.jsonl \
    --prices /absolute/path/prices.json
```

The checker writes its output to `pool/results.json`.

Both dev and eval runs are supported. Ground truth files are already provided in the graph packages; no additional answer keys are required.

## 4. Evaluation rules

- You may execute multiple queries of the same type and multiple runs of the same query. The checker does not require every query type to be executed.
- At most one run per graph, split and query ID may be marked as `shipped: true`.
- Reference runs must refer to the same graph, split and query ID.
- For Q4, return one predicted label per entity, as in the common queries.
- For Q7, provide the blocking candidates as in the common queries.

The original effectiveness metrics and gateway pricing rules remain unchanged.

## 5. Q8 and reuse

Q8 may be executed independently, by reusing the results of a Q1 run, or by combining reuse with additional semantic calls.

To declare reuse, set `source_run_id` to the corresponding Q1 run ID.

| Q8 | Q1 source | Grouping |
|---|---|---|
| g02-Q8 | g02-Q1 | Decade |
| g03-Q8 | g03-Q1 | Decade |
| g04-Q8 | g04-Q1 | Decade |
| g05-Q8 | g05-Q1 | Platform |
| g06-Q8 | g06-Q1 | Decade |
| g07-Q8 | g05-Q1 | Decade |

The source run must belong to the same graph and split. When no additional semantic calls are made, the source must cover all the required inputs.

Count distinct positive entities within each group. A game released on multiple platforms contributes once to each corresponding platform.