"""Compare returned IDs against exact search over the same collection."""

import json
from pathlib import Path
import subprocess
import sys

K = 10
INDEX = "documents_embedding_hnsw"
MODES = {
    "exact": "SET LOCAL enable_indexscan = off;",
    "hnsw": "SET LOCAL hnsw.iterative_scan = off;",
    "strict": "SET LOCAL hnsw.iterative_scan = strict_order;",
    "strict_limited": """
        SET LOCAL hnsw.iterative_scan = strict_order;
        SET LOCAL hnsw.max_scan_tuples = 50;
    """,
}


def query(container, statement):
    result = subprocess.run(
        [
            "docker", "exec", "-e", "PGPASSWORD=local-only", "-i", container,
            "psql", "-XqAt", "-h", "127.0.0.1", "-U", "postgres",
            "-v", "ON_ERROR_STOP=1",
        ],
        input=statement,
        check=True,
        stdout=subprocess.PIPE,
        text=True,
    )
    return result.stdout


def plan_nodes(node):
    yield node
    for child in node.get("Plans", []):
        yield from plan_nodes(child)


def measure(container, collection, mode):
    predicate = f"WHERE collection = '{collection}'" if collection else ""
    select = f"""
        SELECT id FROM documents {predicate}
        ORDER BY embedding <-> '[0,0,0]'::vector
        LIMIT {K}
    """
    settings = MODES[mode]
    if mode != "exact":
        # Select the HNSW path for this comparison. The plan is checked below.
        settings += "SET LOCAL enable_seqscan = off;"
    output = query(container, f"""
        LOAD 'vector';
        BEGIN READ ONLY;
        SET LOCAL hnsw.ef_search = 40;
        SET LOCAL max_parallel_workers_per_gather = 0;
        {settings}
        SELECT jsonb_object_agg(name, current_setting(name))
        FROM unnest(ARRAY[
            'hnsw.ef_search', 'hnsw.iterative_scan', 'hnsw.max_scan_tuples',
            'hnsw.scan_mem_multiplier', 'work_mem', 'enable_indexscan',
            'enable_seqscan', 'max_parallel_workers_per_gather'
        ]) AS settings(name);
        EXPLAIN (ANALYZE, FORMAT JSON, TIMING OFF, SUMMARY OFF) {select};
        SELECT 'ids:';
        {select};
        ROLLBACK;
    """)
    settings_text, measurements = output.split("\n", 1)
    plan_text, ids_text = measurements.split("\nids:\n", 1)
    plan = json.loads(plan_text)[0]["Plan"]
    ids = [int(value) for value in ids_text.splitlines()]
    index_used = any(node.get("Index Name") == INDEX for node in plan_nodes(plan))
    if index_used != (mode != "exact") or plan["Actual Rows"] != len(ids):
        raise RuntimeError(f"Unexpected plan or result count for {collection}/{mode}")
    return {"ids": ids, "plan": plan, "settings": json.loads(settings_text)}


def main(container):
    version, extension = query(container, """
        SHOW server_version;
        SELECT extversion FROM pg_extension WHERE extname = 'vector';
    """).splitlines()
    report = {"postgres": version, "pgvector": extension, "k": K, "rows": []}
    print(f"PostgreSQL {version} | pgvector {extension}")
    print("collection,eligible,mode,returned,exact_hits,recall_at_k")
    for collection in (None, "common", "regular", "rare"):
        predicate = f"WHERE collection = '{collection}'" if collection else ""
        eligible = int(query(container, f"SELECT count(*) FROM documents {predicate};"))
        exact = measure(container, collection, "exact")
        reference = set(exact["ids"])
        for mode in MODES:
            result = exact if mode == "exact" else measure(container, collection, mode)
            hits = len(reference.intersection(result["ids"]))
            recall = hits / len(reference)
            row = {
                "collection": collection or "all", "eligible": eligible, "mode": mode,
                "returned": len(result["ids"]), "exact_hits": hits, "recall": recall,
                **result,
            }
            report["rows"].append(row)
            print(f"{row['collection']},{eligible},{mode},{row['returned']},{hits},{recall:.2f}")

    path = Path("results/measurements.json")
    path.parent.mkdir(exist_ok=True)
    path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main(sys.argv[1])
