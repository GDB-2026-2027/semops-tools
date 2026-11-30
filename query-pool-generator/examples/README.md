# Example query specifications

These JSON files are for the `films` domain. The enabled Q1, Q2, Q3, Q4, Q6, Q7, and Q8 files reproduce the original film ground truth on both `dev` and `eval`. Q5 is not supported. For commands and JSON rules, see the [main README](../README.md).

## Q1 variants

| File | Filter | Enabled |
| --- | --- | --- |
| `g01-Q1.json` | Films dealing with the Second World War; original Q1 | `true` |
| `g01-Q1-and.json` | Action films **and** films dealing with the Second World War | `false` |
| `g01-Q1-or.json` | Action films **or** films dealing with the Second World War | `false` |

Only the base file reproduces the original Q1. The AND and OR files demonstrate combined conditions using `P136` (genre) and `P921` (main subject). SPARQL joined patterns or `UNION` define the answer; `ground_truth_property_operator` sets the evidence rule. To try another version, disable the current Q1 file and enable the chosen one. Only one enabled file may use `query_id: "g01-Q1"`.

Run `./pool.sh stats examples/g01-Q1.json data/dev` from the repository root. For the original film development data, the base Q1 has 1,000 evaluable films, 200 `path=1` answers, and 178 `direct=1` answers. When enabled individually, the AND example has 980 evaluable films and 36 positives; the OR example has 982 evaluable films and 334 positives.

## Adapting the other examples

Each JSON file can be copied and edited as a starting point. The original `g01-Q4.json` uses `ex:set-q4_input` to reproduce the original classification. For a new Q4 with different labels, use `ex:set-main` in `ground_truth_query`; the generator then recalculates `q4_input` for the generated graph.

The example queries and Wikidata values are specific to films. For games, adapt the `domain`, question, language expression, SPARQL patterns, properties, and values to the game data.