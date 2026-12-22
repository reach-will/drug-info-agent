# Agents and tools

**In short:** an agent is a language model that chooses its own next step.
A tool is a function it can call, such as our
[dense search](dense-search.md). The model asks for the call, our code runs
it, and the model reads the result and decides what to do next.

## Learn it from

1. [Anthropic: Building effective agents](https://www.anthropic.com/engineering/building-effective-agents)
   Start here. Read "What are agents?", "When (and when not) to use agents"
   and "Agents". It separates agents from workflows, where code fixes the
   steps.
2. [Google: Function calling](https://ai.google.dev/gemini-api/docs/function-calling)
   Read the opening for what a tool call is and what it's used for.
3. [Google ADK: Function tools](https://adk.dev/tools-custom/function-tools/)
   Read "How it works" and "Define function signatures". The model reads
   the function's name and docstring to decide when to call it.

All opened on 2026-12-21 and read in part.

## Check yourself

Our own questions:

- Who runs the search: the model or our code?
- The search always returns 10 passages. Why can't the agent treat that as
  a sign that the answer is there?
- When would one fixed search, then one answer, be the better design?

## In this project

- **One tool:** `search_drug_labels()` returns the 10 closest
  [passages](drug-labels-and-gold-passages.md#passage), with the drug name
  and passage number the agent needs to show its source.
- **What it decides:** the words to search for, whether to search again, and
  whether the passages answer the question.
- **What its instructions ask for:** answer only from the passages, say when
  the drug label has no answer, and send
  [clinical questions](pharmacy-technicians.md#who-answers-what) to a
  pharmacist. Every answer ends with a line that says which of these it
  was. Its [evals](evals.md) will show how often it's right.
- **Model:** see [decision 0013](../docs/decisions/0013-gemini-flash-lite.md).
- **Code:** [`agent.py`](../src/drug_info_agent/agent.py), with
  `PassageSearch` in [`dense.py`](../src/drug_info_agent/dense.py).
