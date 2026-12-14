# Drug-name filter

## The idea

Most questions name their drug ("What is Acamprosate Calcium used to
treat?"). So a simple baseline: if the question contains a drug label's
drug name, search only that drug label's passages. If it names none,
search everything.

It's worth measuring because it's cheap. If a filter this simple beats a
better search model, that's a finding in itself.

## How it matches

- Case doesn't matter, but whole words do: "Aspirin" matches "aspirin"
  but not "aspirins".
- If several drug names appear, all their drug labels are searched.
- 11,485 of the 13,273 answerable questions contain their own drug label's
  drug name. 517 contain only another drug label's name, and 1,271 none.

## Failure mode

The filter is hard: it hides every drug label the question doesn't name.
When a question names a near-duplicate, such as "acetazolamide" for the
*Acetazolamide Extended-Release* drug label, the right drug label is
never searched. That's why the filter lowers label-finding at 10. See
[findings](../findings.md).

A softer version would boost named drug labels instead of hiding the
others. Not tried yet.

## Code

- [`across_labels.py`](../../src/drug_label_assistant/across_labels.py):
  `DrugNameMatcher` and `search_named_drugs()`, which works with BM25 or
  dense search.
