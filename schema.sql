CREATE EXTENSION vector;

CREATE TABLE documents (
    id integer PRIMARY KEY,
    collection text NOT NULL,
    embedding vector(3) NOT NULL
);

-- Radius increases with id. The small deterministic offsets
-- avoid a corpus consisting of a single straight line.
INSERT INTO documents
SELECT id,
       CASE WHEN id % 100 = 0 THEN 'rare'
            WHEN id % 10 = 0 THEN 'regular'
            ELSE 'common' END,
       ARRAY[id / 100.0, (id % 17) / 1000.0, (id % 29) / 1000.0]::vector
FROM generate_series(1, 12000) AS series(id)
ORDER BY id;

SET max_parallel_maintenance_workers = 0;
CREATE INDEX documents_embedding_hnsw
    ON documents USING hnsw (embedding vector_l2_ops)
    WITH (m = 16, ef_construction = 64);
ANALYZE documents;
