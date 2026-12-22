# Wiki

The wiki is what we've learned from our sources and questions, written in
plain words and linked together. It helps you understand this project and
make decisions about it.

Claude writes and maintains it. The maintainer chooses the sources, asks
the questions and corrects what's wrong.

The idea comes from Andrej Karpathy's
[LLM Wiki](https://gist.github.com/karpathy/442a6bf555914893e9891c11519de94f),
adapted to this project.

## Wiki or docs?

- **The wiki** is what we understand now. Rewrite a page whenever we learn
  something new.
- **The [project docs](../docs/README.md)** hold what we decided and why.
  The [main README](../README.md) holds what we measured and how to run the
  project. Measurements and decisions are records: add a new one instead of
  rewriting an old one.

A wiki page can explain a measurement or a decision. It links to the
record, so the two don't drift apart.

## How a page is laid out

1. **In short:** the idea in a sentence or two, linked to the pages it
   builds on.
2. **Learn it from:** outside sources that teach it, and which part to read.
3. **Check yourself:** questions to try without looking.
4. **In this project:** how we use it, with links to the code, results and
   decisions.

Link a term to its page where it first appears on a page, so a reader can
follow any idea from the sentence they're in. Link to pages that exist;
don't make one just to have a link.

Outside sources teach the idea. Our own words cover only what no outside
source can: this project and its data.

## Pages

### Who it's for

- [Pharmacy technicians](pharmacy-technicians.md): who this project is
  for, their exam, and where an agent could help.
- [Pharmacy standards for drug requests](pharmacy-standards.md): ASHP,
  OBRA '90, USP, ISMP, and communication rules that shape what we test.

### The data

- [Drug labels and gold passages](drug-labels-and-gold-passages.md):
  the data, and what "right answer" means here.
- [FDARxBench](fdarxbench.md): where the questions come from, and what
  that means for the scores.

### How search works

- [BM25](bm25.md): keyword search.
- [Dense search](dense-search.md): meaning search with embeddings.
- [Drug-name filter](drug-name-filter.md): the simple baseline
  that searches only the drug labels a question names.
- [Rerankers](rerankers.md): a second, more careful look at search results.

### How the agent works

- [Agents and tools](agents.md): a model that chooses its next step, and the
  search it can call.

### How we test

- [Search metrics](search-metrics.md): recall@k, hit rate and MRR, for
  passages and for drug labels.
- [Searching one drug label or all of them](one-or-all-drug-labels.md):
  the paper's easier setting and one closer to real use.
- [Evals](evals.md): how to test answers that can vary.

### About this wiki

- [Wiki walks](wiki-walks.md): learning by following links, and when to
  group, split or link pages.

### Sources

- [Sources](sources.md): the outside pages this project relies on.

Every new page gets a line under one of these headings.
