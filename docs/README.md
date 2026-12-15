# Project wiki

Everything about how this project works and why, in plain words. It grows
with the code: each step updates the pages it touches in the same commit.

## Start here

- [Findings](findings.md): what the results have shown so far.
- [Pipeline](pipeline.md): how to run each step, what it reads and
  writes, and what the tests check.

## Concepts

One page per idea, each linked to the code that uses it.

- [Drug labels and gold passages](concepts/drug-labels-and-gold-passages.md):
  the data, and what "right answer" means here.
- [Recall@k](concepts/recall-at-k.md): how search is scored, for passages
  and for drug labels.
- [Within-label vs across-label search](concepts/within-vs-across-label-search.md):
  the paper's easy setting and the realistic one.
- [BM25](concepts/bm25.md): keyword search.
- [Dense search](concepts/dense-search.md): meaning search with embeddings.
- [Drug-name filter](concepts/drug-name-filter.md): the simple baseline
  that searches only the drug labels a question names.

## Decisions

One page per decision: what was decided, why, and what else was
considered.

| # | Decision |
|---|---|
| [0001](decisions/0001-fdarxbench-and-openfda.md) | Use FDARxBench and openFDA as the data |
| [0002](decisions/0002-passages-as-is.md) | Use FDARxBench's passages as they are, without re-chunking |
| [0003](decisions/0003-search-in-python.md) | Run search in Python with numpy |
| [0004](decisions/0004-ranx-for-metrics.md) | Score retrieval with ranx, not hand-written metrics |
| [0005](decisions/0005-google-adk.md) | Build the agent with Google ADK only |
| [0006](decisions/0006-postgres-in-docker.md) | Run Postgres in Docker for the openFDA tables |
| [0007](decisions/0007-local-embeddings.md) | Use a free local embedding model as the baseline |

## Adding to the wiki

- A new idea gets a page in `concepts/` and a line above.
- A new decision gets the next number in `decisions/`, using the same
  headings as the others. A changed decision gets a new page that says
  which one it replaces; old pages stay as a record.
- New results go in [findings.md](findings.md), saying only what the
  numbers support.
