# Pharmacy technicians

**In short:** the people this project is for. They are often the first to
hear a question about a medicine. They can pass on some printed facts from the
[drug label](drug-labels-and-gold-passages.md#drug-label), and
they send questions that need clinical judgment to a pharmacist.

## Learn it from

1. [US Bureau of Labor Statistics: Pharmacy technicians](https://www.bls.gov/ooh/healthcare/pharmacy-technicians.htm)
   Start here for what the job involves, where technicians work, and
   certification.
2. [University of Connecticut: Drug information course](https://continuingeducation.pharmacy.uconn.edu/course/druginformation)
   The most useful one for this project. It covers which drug information
   questions a technician may handle, and when to refer. We read only the
   course page.
3. [O*NET: Pharmacy technicians](https://www.onetonline.org/link/summary/29-2052.00)
   A detailed list of tasks.
4. [IBM: What is agentic RAG?](https://www.ibm.com/think/topics/agentic-rag)
   Read "Agentic RAG vs. traditional RAG systems", then "Is agentic RAG
   better than traditional RAG?" for its downsides.

All opened on 2026-12-16.

## The exam

The Pharmacy Technician Certification Exam (PTCE) is run by PTCB. Some
states and employers require certification (BLS).

- [What PTCB changed for 2026](https://ptcb.org/news/ptce-job-analysis-study/):
  the exam keeps its four areas, with more weight on federal requirements
  and order entry.
- [Exam outline](https://www.ptcb.org/lib24watch/files/pdf/168), read on
  2026-12-15. On 2026-12-16 the site refused our automatic check, so open it
  in a browser. It covers topics this project can use for test questions:
  strengths and dosage forms, storage, recalls, and issues that need a
  pharmacist.

## Who answers what

From the University of Connecticut course page. The exact limits depend on
the state, the pharmacist in charge and the workplace.

| Technician may handle | Goes to the pharmacist |
|---|---|
| Facts read exactly as printed, such as an ingredient or storage statement, when permitted | Side effects, interactions, contraindications, missed doses, pregnancy and breastfeeding |
| Collecting details before referring: who is asking, the medicine and its form, the exact question, how urgent it is, and how to call back | Anything uncertain: "When uncertain, stop and refer." |

## Where an agent could help

These are our ideas, not proven benefits. "Agentic" means the AI chooses
which source to look in and what to do next, instead of always running one
search.

| In the job | What the agent could do | Status |
|---|---|---|
| Look up a printed fact | Find it in the drug label and show the source | Planned |
| Notice shortages and recalls (technicians alert pharmacists to shortages) | Look them up in openFDA's tables | Planned |
| Refer a question | Collect the details above and draft the request, for the technician to approve | Planned |

A study of exam-style pharmacy questions,
[DrugRAG](https://arxiv.org/abs/2512.14896), found that giving models drug
information raised the scores of all five models it tested, by 7 to 21
points. It used 141 licensing-style questions, not technicians' daily work,
so it doesn't show that this project would help them.

## Check yourself

Our own questions:

- A customer asks how to store a medicine, and another asks if they can take
  it while pregnant. Who should answer each, and why?
- Why would this need an agent, and not just search?
- What evidence would show that it helps a technician?

## In this project

- **The maintainer chose this user** (confirmed 2026-12-16).
- **The test data wasn't made for them.** [FDARxBench](fdarxbench.md) was
  built for FDA reviewers, so the agent has its own [eval](evals.md) questions in
  [`questions.json`](../evals/agent/questions.json).
- **The maintainer decided** (2026-12-18): when the drug label has an
  answer but the question belongs with a pharmacist, such as an
  interaction, the agent shows the printed text with its source and
  says a pharmacist must handle it. It doesn't answer it as advice.
- **Professional standards:** see
  [pharmacy standards for drug requests](pharmacy-standards.md) for the
  wider ASHP, OBRA '90, USP, ISMP, and counseling rules that inform our
  tests.
