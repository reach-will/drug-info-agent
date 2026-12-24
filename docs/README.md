# Project docs

What this project decided and why. The ideas behind it are explained in
the [wiki](../wiki/README.md). Each step updates the pages it touches in
the same commit.

## Start here

- [Results](../README.md#results-so-far): what the scores show so far, in the main
  README.
- [How to run](../README.md#how-to-run): the commands, in the main README.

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
| [0008](decisions/0008-plain-code-agent-evals.md) | Score the agent with plain code checks |
| [0009](decisions/0009-evals-beside-results.md) | Keep each eval's code beside its results |
| [0010](decisions/0010-gemini-helium.md) | Start the agent on Gemini Helium |
| [0011](decisions/0011-hit-rate-and-mrr.md) | Score search across all drug labels with hit rate and MRR |
| [0012](decisions/0012-outcome-line.md) | End each answer with an outcome line |
| [0013](decisions/0013-gemini-flash-lite.md) | Run the agent on Gemini 3.5 Flash-Lite, which replaces 0010 |
| [0014](decisions/0014-drug-name-filter-and-two-step-agent.md) | Filter search by drug name and split lookup from outcome |
| [0015](decisions/0015-fixed-sql-recalls-and-shortages.md) | Query recalls and shortages with parameterized SQL tools |
| [0016](decisions/0016-pharmacist-request-confirmation.md) | Save pharmacist requests only after ADK confirmation |
| [0017](decisions/0017-deepeval-qwen-judge.md) | Use DeepEval with Qwen as the LLM judge |
| [0018](decisions/0018-structured-lookup-result.md) | Use a structured LookupResult schema between agents |
| [0019](decisions/0019-hybrid-retrieval-rrf.md) | Use hybrid BM25 + dense retrieval with RRF |

## Adding to the docs

- A new decision gets the next number in `decisions/`, using the same
  headings as the others. A changed decision gets a new page that says
  which one it replaces; old pages stay as a record.
- New results go in the [main README](../README.md#results-so-far), saying only
  what the numbers support.
