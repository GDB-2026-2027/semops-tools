"""Build query-specific RDF graphs and ground truth from student JSON specs."""
from __future__ import annotations

import argparse
import csv
import json
import logging
import re
import shutil
import sys
import tempfile
from collections import Counter, defaultdict
from pathlib import Path

from jsonschema import Draft202012Validator
from rdflib import BNode, Graph, Literal, URIRef
from rdflib.plugins.sparql import prepareQuery
from rdflib.plugins.sparql.parserutils import CompValue

SCHEMA = json.loads((Path(__file__).parent / "query.schema.json").read_text())
WD = "http://www.wikidata.org/entity/"
WDT = "http://www.wikidata.org/prop/direct/"
EX = "http://example.org/semop/"
IN_SET = URIRef(EX + "inSet")
TAU = URIRef(EX + "tau")
PREFIXES = {
    "wd": WD, "wdt": WDT, "ex": EX,
    "xsd": "http://www.w3.org/2001/XMLSchema#",
    "rdfs": "http://www.w3.org/2000/01/rdf-schema#",
    "schema": "http://schema.org/",
}
KEY_VARS = {
    "Q1": ("entity",), "Q2": ("entity",), "Q3": ("entity",),
    "Q4": ("entity", "label"), "Q6": ("left", "right"),
    "Q7": ("left", "right"), "Q8": ("entity", "group"),
}
_REPORTED_DATE_SOURCES = set()


class Invalid(ValueError):
    pass


def require(condition, message):
    if not condition:
        raise Invalid(message)


def walk(value):
    if isinstance(value, CompValue):
        yield value
        for child in value.values():
            yield from walk(child)
    elif isinstance(value, (dict, list, tuple)):
        children = value.values() if isinstance(value, dict) else value
        for child in children:
            yield from walk(child)


def compiled(query, variables):
    try:
        prepared = prepareQuery(query, initNs=PREFIXES)
    except Exception as exc:
        raise Invalid(f"Invalid SPARQL: {exc}") from exc
    algebra = prepared.algebra
    require(algebra.name == "SelectQuery", "Only SELECT queries are allowed")
    require(tuple(map(str, algebra.PV)) == variables,
            f"SELECT variables must be {variables} in this order")
    require(not algebra["datasetClause"], "FROM / FROM NAMED are forbidden")
    forbidden = {
        "ServiceGraphPattern", "DatasetClause", "Slice", "Graph",
        "Builtin_RAND", "Builtin_UUID", "Builtin_STRUUID", "Builtin_NOW",
        "Builtin_BNODE", "Aggregate_Sample",
    }
    for node in walk(algebra):
        require(node.name not in forbidden, f"Unsupported SPARQL feature: {node.name}")
    return prepared


def read_spec(path):
    def unique(pairs):
        result = {}
        for key, value in pairs:
            require(key not in result, f"Duplicate JSON key: {key}")
            result[key] = value
        return result

    spec = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique)
    require(isinstance(spec, dict) and type(spec.get("enabled")) is bool,
            f"{path}: enabled must be true or false")
    if not spec["enabled"]:
        return spec
    errors = list(Draft202012Validator(SCHEMA).iter_errors(spec))
    require(not errors, "; ".join(f"{list(e.path)}: {e.message}" for e in errors))
    qtype = spec["query_type"]
    require("/" not in spec["query_id"] and "\\" not in spec["query_id"]
            and spec["query_id"] not in {".", ".."},
            "query_id must be a single path component")
    require(set(spec["ground_truth_properties"]) <= set(spec["hidden_properties"]),
            "ground_truth_properties must be included in hidden_properties")
    for field, variables in (
        ("ground_truth_query", KEY_VARS[qtype]),
        ("direct_query", ("entity",)),
        ("restriction_query", ("entity",)),
        ("grouping_query", ("entity", "group")),
        ("left_set_query", ("entity",)),
        ("right_set_query", ("entity",)),
    ):
        if field in spec:
            compiled(spec[field], variables)
    if qtype == "Q4":
        labels = spec["labels"]
        ids = spec["label_ids"]
        require(set(labels) == set(ids), "label_ids must map every declared label")
        require(len(set(ids.values())) == len(labels), "Each label needs a distinct Q-ID")
        require(all("|" not in label for label in labels), "Q4 labels cannot contain '|'")
    return spec


def select(graph, query, variables):
    try:
        rows = set()
        for row in graph.query(compiled(query, variables)):
            require(all(x is not None and not isinstance(x, BNode) for x in row),
                    "Unbound or blank-node result")
            rows.add(tuple(row))
        return rows
    except Invalid:
        raise
    except Exception as exc:
        raise Invalid(f"SPARQL evaluation failed: {exc}") from exc


def qid(value):
    if isinstance(value, URIRef) and str(value).startswith(WD):
        result = str(value)[len(WD):]
    else:
        require(isinstance(value, Literal), f"Expected Wikidata IRI or Q-ID: {value}")
        result = str(value)
    require(re.fullmatch(r"Q[1-9][0-9]*", result), f"Invalid Q-ID: {result}")
    return result


def prop_id(predicate):
    match = re.fullmatch(
        r"https?://www\.wikidata\.org/prop/(?:[A-Za-z-]+/)*(P[1-9][0-9]*)",
        str(predicate),
    )
    return match.group(1) if match else None


def members(graph, name):
    result = {qid(s) for s in graph.subjects(IN_SET, URIRef(EX + "set-" + name))}
    require(result, f"Missing or empty RDF set: {name}")
    return result


def selected_members(full, visible, query, name):
    original = {qid(row[0]) for row in select(full, query, ("entity",))}
    masked = {qid(row[0]) for row in select(visible, query, ("entity",))}
    require(original, f"{name} must return a nonempty set")
    require(original == masked, f"{name} changes after masking")
    return original


def covered_subjects(graph, properties, operator, positive_inputs):
    """Keep fully covered inputs, plus proven OR positives with partial coverage."""
    by_property = {
        pid: {qid(subject) for subject in graph.subjects(URIRef(WDT + pid), None)
              if isinstance(subject, URIRef) and str(subject).startswith(WD)}
        for pid in properties
    }
    covered = set.intersection(*by_property.values())
    if operator == "OR":
        covered |= positive_inputs & set.union(*by_property.values())
    return covered, by_property


def replace_set(graph, name, entities):
    target = URIRef(EX + "set-" + name)
    graph.remove((None, IN_SET, target))
    for entity in entities:
        graph.add((URIRef(WD + entity), IN_SET, target))


class HistoricalDateFilter(logging.Filter):
    """Replace RDFLib's traceback for negative-year dates with a short notice."""

    def __init__(self):
        super().__init__()
        self.count = 0

    def filter(self, record):
        error = record.exc_info[1] if record.exc_info else None
        if (record.name == "rdflib.term"
                and "Datatype=http://www.w3.org/2001/XMLSchema#dateTime" in record.getMessage()
                and isinstance(error, ValueError)
                and re.search(r"Invalid isoformat string: '-[0-9]{4,}-[0-9]{2}-[0-9]{2}T", str(error))):
            self.count += 1
            return False
        return True


def load_graph(directory):
    graph = Graph()
    date_filter = HistoricalDateFilter()
    term_logger = logging.getLogger("rdflib.term")
    term_logger.addFilter(date_filter)
    try:
        for name in ("graph.nt", "hidden.nt"):
            path = directory / name
            require(path.is_file(), f"Missing input: {path}")
            graph.parse(path, format="nt")
    finally:
        term_logger.removeFilter(date_filter)
    source = directory.resolve()
    if date_filter.count and source not in _REPORTED_DATE_SOURCES:
        print(f"Note: {date_filter.count} dates with negative years in {directory} "
              "could not be converted to Python datetime; their RDF literals were preserved.",
              file=sys.stderr)
        _REPORTED_DATE_SOURCES.add(source)
    tau_count = sum(1 for _ in graph.triples((None, TAU, None)))
    graph.remove((None, TAU, None))
    return graph, tau_count


def hide_properties(graph, hidden):
    visible, new_hidden = Graph(), Graph()
    counts = Counter()
    for triple in graph:
        pid = prop_id(triple[1])
        if pid in hidden:
            new_hidden.add(triple)
            counts[pid] += 1
        else:
            visible.add(triple)
    require(sum(counts.values()) > 0,
            "None of the declared hidden properties occurs in the input graph")
    return visible, new_hidden, counts


def write_json(path, value):
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False, sort_keys=True) + "\n",
                    encoding="utf-8")


def write_csv(path, columns, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(columns)
        writer.writerows(rows)


def write_nt(path, graph):
    require(not any(isinstance(term, BNode) for triple in graph for term in triple),
            "Blank nodes unsupported in deterministic output")
    path.write_text("".join(sorted(graph.serialize(format="nt").splitlines(keepends=True))),
                    encoding="utf-8")


def write_sets(path, graph):
    prefix = EX + "set-"
    rows = sorted((str(obj)[len(prefix):], qid(subject))
                  for subject, obj in graph.subject_objects(IN_SET)
                  if str(obj).startswith(prefix))
    write_csv(path, ("set_id", "qid"), rows)


def prepare_one(spec, source, stage, dataset):
    qtype = spec["query_type"]
    full, tau_count = load_graph(source)
    gt_properties = set(spec["ground_truth_properties"])
    property_operator = spec.get("ground_truth_property_operator", "AND")
    raw = select(full, spec["ground_truth_query"], KEY_VARS[qtype])
    positive_inputs = {qid(row[0]) for row in raw}
    covered, by_property = covered_subjects(full, gt_properties, property_operator,
                                            positive_inputs)
    hidden_ids = set(spec["hidden_properties"])
    visible, hidden_graph, hidden_counts = hide_properties(full, hidden_ids)
    require(not select(visible, spec["ground_truth_query"], KEY_VARS[qtype]),
            "GT query still returns rows on masked graph; check hidden_properties")

    warnings = []
    absent = sorted(hidden_ids - set(hidden_counts))
    if absent:
        warnings.append(f"Hidden properties absent in {dataset}: {absent}")
    if not raw:
        warnings.append("Empty ground truth")
    stats = {"query_id": spec["query_id"], "data_set": dataset,
             "ground_truth_properties": sorted(gt_properties),
             "ground_truth_property_operator": property_operator,
             "hidden_properties": sorted(hidden_ids), "n_triples_full": len(full),
             "n_tau_removed": tau_count, "n_triples_hidden": len(hidden_graph),
             "hidden_property_triples": dict(sorted(hidden_counts.items()))}
    csv_name = qtype.lower() + ".csv"

    if qtype in ("Q6", "Q7"):
        left_query = spec.get("left_set_query")
        right_query = spec.get("right_set_query")
        left_original = (selected_members(full, visible, left_query, "left_set_query")
                         if left_query else members(full, qtype.lower() + "_left"))
        right = (selected_members(full, visible, right_query, "right_set_query")
                 if right_query else members(full, qtype.lower() + "_right"))
        left = left_original & covered
        if not left:
            warnings.append("No left inputs have every ground-truth property")
        all_pairs = {(qid(a), qid(b)) for a, b in raw}
        require(all(a in left_original and b in right for a, b in all_pairs),
                "GT has pairs outside the selected join sets")
        pairs = {(a, b) for a, b in all_pairs if a in left}
        size = len(left) * len(right)
        stats.update(n_left_original=len(left_original), n_left=len(left),
                     n_excluded_missing_gt_properties=len(left_original - left),
                     n_right=len(right), n_pairs=size, n_positive_pairs=len(pairs),
                     positive_rate=len(pairs) / size if size else None)
        coverage_base = left_original | right
        coverage_candidates = left_original
        if dataset == "eval":
            if qtype == "Q7" and not left_query:
                pool_left = members(full, "pool_q7_left")
                require(pool_left <= left_original,
                        "Pool left set is not a subset of join left set")
            else:
                pool_left = left_original
            pool_left &= left
            stats["pool"] = {"n_inputs_or_pairs": len(pool_left) * len(right),
                             "n_positives": sum(a in pool_left for a, _ in pairs)}
            if qtype == "Q7":
                replace_set(visible, "pool_q7_left", pool_left)
        replace_set(visible, qtype.lower() + "_left", left)
        if right_query:
            replace_set(visible, qtype.lower() + "_right", right)
        columns, csv_rows = ("left", "right"), sorted(pairs)
    else:
        main_original = members(full, "main")
        main = main_original & covered
        if not main:
            warnings.append("No main inputs have every ground-truth property")
        eligible = main
        coverage_base = main_original
        coverage_candidates = main_original
        if qtype == "Q3":
            restriction = spec["restriction_query"]
            restricted = {qid(row[0]) for row in select(visible, restriction, ("entity",))}
            require(restricted == {qid(row[0]) for row in select(full, restriction, ("entity",))},
                    "Q3 structural restriction changes after masking")
            require(restricted and restricted <= main_original,
                    "Q3 restriction must return a nonempty subset of main")
            eligible = restricted & main
            stats["restriction_rate"] = len(eligible) / len(main) if main else None
            if stats["restriction_rate"] is not None and not 0.10 <= stats["restriction_rate"] <= 0.40:
                warnings.append("Q3 restriction outside the brief range of 10–40%")

        all_positives = {qid(row[0]) for row in raw}
        require(all_positives <= (restricted if qtype == "Q3" else main_original),
                "GT contains entities outside the prescribed input set")
        positives = all_positives & eligible
        if qtype in ("Q1", "Q2", "Q3"):
            all_direct = {qid(row[0]) for row in select(full, spec["direct_query"], ("entity",))}
            require(all_direct <= all_positives, "Direct answers must be a subset of path answers")
            direct = all_direct & eligible
            require(not select(visible, spec["direct_query"], ("entity",)),
                    "Direct query still returns rows on masked graph")
            columns = ("qid", "direct", "path")
            csv_rows = [(e, int(e in direct), int(e in positives)) for e in sorted(eligible)]
        elif qtype == "Q4":
            labels_by_entity = defaultdict(set)
            for entity, label in raw:
                require(isinstance(label, Literal) and str(label) in spec["labels"],
                        "Q4 GT labels must match declared literal labels")
                if qid(entity) in eligible:
                    labels_by_entity[qid(entity)].add(str(label))
            eligible = positives
            replace_set(visible, "q4_input", eligible)
            ids = spec["label_ids"]
            csv_rows = []
            for entity in sorted(labels_by_entity):
                names = sorted(labels_by_entity[entity], key=ids.__getitem__)
                csv_rows.append((entity, "|".join(ids[name] for name in names),
                                 "|".join(names), len(names)))
            columns = ("qid", "labels", "label_names", "k")
            label_counts = Counter(label for labels in labels_by_entity.values() for label in labels)
            stats.update(label_counts={name: label_counts[name] for name in spec["labels"]},
                         n_label_assignments=sum(map(len, labels_by_entity.values())),
                         main_coverage=len(eligible) / len(main) if main else None)
        else:  # Q8
            def groups(graph):
                found = defaultdict(set)
                for entity, group in select(graph, spec["grouping_query"], ("entity", "group")):
                    found[qid(entity)].add(group)
                return found

            group_sets = groups(visible)
            require(group_sets == groups(full), "Q8 grouping changes after masking")
            require(set(group_sets) == main_original and all(len(v) == 1 for v in group_sets.values()),
                    "Q8 grouping must provide one group for each main entity")
            group_map = {entity: next(iter(values)) for entity, values in group_sets.items()}
            for group in group_map.values():
                decade = str(group)
                require(re.fullmatch(r"[0-9]+", decade) and int(decade) % 10 == 0,
                        "Q8 groups must be numeric decades")
            require(all(group_map[qid(entity)] == group for entity, group in raw),
                    "Q8 GT group differs from grouping query")
            sizes = Counter(str(group_map[entity]) for entity in eligible)
            counts = Counter(str(group) for entity, group in raw if qid(entity) in eligible)
            columns = ("decade", "positives", "group_size")
            csv_rows = [(group, counts[group], sizes[group]) for group in sorted(sizes)]
            stats["positive_group_counts"] = dict(counts)

        n = len(eligible)
        stats.update(n_main_original=len(main_original), n_main=len(main),
                     n_excluded_missing_gt_properties=len(main_original - main),
                     n_input_entities=n,
                     n_positive_entities=len(positives),
                     positive_rate=len(positives) / n if n and qtype != "Q4" else None)
        if dataset == "eval":
            pool = members(full, "pool_main")
            require(pool <= main_original, "pool_main is not a subset of main")
            replace_set(visible, "pool_main", pool & main)
            pool &= eligible
            stats["pool"] = {"n_inputs_or_pairs": len(pool), "n_positives": len(pool & positives)}
        replace_set(visible, "main", main)

    stats["ground_truth_property_coverage"] = {
        pid: {"n_subjects": len(by_property[pid] & coverage_candidates),
              "rate": len(by_property[pid] & coverage_candidates) / len(coverage_candidates)}
        for pid in sorted(gt_properties)
    }

    coverage = defaultdict(set)
    for subject, predicate, _ in hidden_graph:
        pid = prop_id(predicate)
        if isinstance(subject, URIRef) and str(subject).startswith(WD):
            entity = str(subject)[len(WD):]
            if entity in coverage_base:
                coverage[pid].add(entity)
    stats["hidden_property_subject_coverage"] = {
        pid: {"n_subjects": len(coverage[pid]),
              "rate": len(coverage[pid]) / len(coverage_base)}
        for pid in sorted(hidden_ids)
    }
    stats["n_triples_visible"] = len(visible)
    stats["warnings"] = warnings

    if stage is not None:
        folder = stage / "graphs" / spec["domain"] / dataset / spec["query_id"]
        folder.mkdir(parents=True)
        write_nt(folder / "graph.nt", visible)
        write_nt(folder / "hidden.nt", hidden_graph)
        write_csv(folder / "gt" / csv_name, columns, csv_rows)
        write_sets(folder / "sets.csv", visible)
        write_json(folder / "statistics.json", stats)
    return {"data_set": dataset, "statistics": stats}


def input_datasets(root, domain):
    if (root / "graph.nt").is_file():
        return [(root.name, root)]
    for parent in (root / domain, root):
        datasets = [(name, parent / name) for name in ("dev", "eval")
                    if (parent / name / "graph.nt").is_file()]
        if datasets:
            return datasets
    raise Invalid(f"No graph.nt found under {root}")


def read_specs(spec_path):
    paths = sorted(spec_path.glob("*.json")) if spec_path.is_dir() else [spec_path]
    require(paths, "No JSON specifications found")
    specs = [spec for path in paths if (spec := read_spec(path))["enabled"]]
    require(len({spec["query_id"] for spec in specs}) == len(specs), "Duplicate query_id")
    return specs


def build(spec_path, data_root, output=None, *, stats_only=False):
    specs = read_specs(spec_path)
    require(specs, "No enabled specifications found")
    if stats_only:
        require(output is None, "Output directory cannot be used in stats mode")
        stage = None
    else:
        require(output is not None, "--out is required")
        output = output.resolve()
        require(not output.exists(), "Output directory already exists")
        require(not output.is_relative_to(data_root.resolve()),
                "Output must be separate from original data root")
        output.parent.mkdir(parents=True, exist_ok=True)
        stage = Path(tempfile.mkdtemp(prefix=".pool-", dir=output.parent))
    try:
        results = [
            {"query_id": spec["query_id"],
             "results": [prepare_one(spec, source, stage, dataset)
                         for dataset, source in input_datasets(data_root, spec["domain"])]}
            for spec in specs
        ]
        if stage is not None:
            stage.rename(output)
    except BaseException:
        if stage is not None:
            shutil.rmtree(stage, ignore_errors=True)
        raise
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    validate_parser = commands.add_parser("validate", help="Validate JSON and SPARQL")
    validate_parser.add_argument("spec", type=Path, help="One JSON specification or a directory")
    stats_parser = commands.add_parser("stats", help="Print statistics without creating files")
    stats_parser.add_argument("spec", type=Path, help="One JSON specification or a directory")
    stats_parser.add_argument("data_dir", type=Path, help="Directory containing input NT files")
    build_parser = commands.add_parser("build", help="Generate query packages")
    build_parser.add_argument("spec", type=Path, help="One JSON specification or a directory")
    build_parser.add_argument("data_dir", type=Path, help="Directory containing input NT files")
    build_parser.add_argument("--out", type=Path, required=True, help="New output directory")
    args = parser.parse_args()
    try:
        if args.command == "validate":
            print(f"{len(read_specs(args.spec))} enabled valid specification(s)")
        else:
            print(json.dumps(build(args.spec, args.data_dir,
                                   args.out if args.command == "build" else None,
                                   stats_only=args.command == "stats"),
                             indent=2, ensure_ascii=False))
    except (Invalid, OSError, ValueError) as exc:
        parser.exit(1, f"ERROR: {exc}\n")


if __name__ == "__main__":
    main()
