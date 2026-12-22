# Pharmacy standards for drug requests

**In short:** the real-world rules that shape how pharmacy staff answer
questions, handle medicines, and escalate risks. They guide what our
[agent](agents.md) should be tested on for
[pharmacy technicians](pharmacy-technicians.md).

## Learn it from

1. [ASHP Guidelines on the Pharmacist's Role in Providing Drug Information](https://academic.oup.com/ajhp/article/72/7/573/5111538)
   (DOI [10.2146/sp150002](https://doi.org/10.2146/sp150002)). Covers the
   systematic approach to handling drug information requests: gathering
   context, searching tiered sources, evaluating evidence, communicating
   clearly, and documenting follow-up.
2. [ISMP: High-Alert Medications in Community/Ambulatory Healthcare](https://www.ismp.org/recommendations/high-alert-medications-community-ambulatory-list)
   Lists medicines (such as anticoagulants, insulins, opioids, and
   hazardous drugs) where errors cause severe harm and extra checks are
   expected.
3. [AHRQ: Health Literacy Universal Precautions Toolkit, Tool 5 (Teach-Back)](https://www.ahrq.gov/health-literacy/improve/precautions/tool5.html)
   Explains verifying understanding in plain language instead of asking
   "Do you understand?".
4. [USP](https://www.usp.org): general chapters `<659>` (Packaging and
   Storage Requirements), `<1136>` / `<1178>` (repackaging), and `<17>`
   (patient-centered prescription container labeling). Full chapter text
   requires USP–NF access.

Background details on OBRA '90 (patient medication records, prospective
drug utilization review, and the offer to counsel) and the Indian Health
Service (IHS) Three Prime Questions were summarized from web search on
2026-12-22; the direct pages above were linked from search results on
2026-12-22 and not read in full.

## The five practices

| Practice / standard | Core rule | Why it matters |
|---|---|---|
| **ASHP systematic approach** | Check who is asking and whether it's patient-specific; pin down the exact question; search authoritative sources first; evaluate fit; communicate limits; document and follow up. | Prevents guessing, mixing up sources, or answering the wrong question. |
| **OBRA '90 and scope of practice** | Technicians handle technical workflow and may offer pharmacist counseling, but must refer clinical judgment (side effects, interactions, missed doses, patient-specific decisions). | Keeps answers inside legal and safety limits. |
| **USP storage & repackaging (`<659>`, `<1178>`)** | Keep moisture-, light-, or temperature-sensitive drugs in the original container with desiccants intact; protect staff from hazardous drugs (for example, don't open or crush them). | Standard vials and pill boxes don't protect sensitive formulations like oral semaglutide (Rybelsus). |
| **ISMP high-alert & look-alike safeguards** | Apply extra care to high-alert drugs and near-duplicate names or dosage forms; double-check the right drug, form, and patient group. | Confusing forms or quoting the wrong population section can cause serious harm. |
| **Plain-language communication (IHS, Teach-Back, auxiliary labels)** | Ask what a medicine is for, how to take it, and what to expect; confirm understanding with Teach-Back; reinforce key warnings with short labels. | A right fact is still a failure if the reader misunderstands or ignores it. |

## Check yourself

Our own questions:

- A patient asks whether they can put a moisture-sensitive tablet into a
  weekly pill box. Which standard applies, and why can the *reason*
  matter alongside "no"?
- How is "Are Doptelet Sprinkle and Doptelet tablets interchangeable mg
  for mg?" different from "Can my customer on Pradaxa take ibuprofen for
  back pain?" under OBRA '90?
- Why is quoting the children's guide for an adult question more than a
  minor citation mistake?

## In this project

These standards give us concrete behaviors to test in our
[evals](evals.md) instead of only checking wording:

- **Scope and referral (OBRA '90):** our `Outcome:` lines
  ([decision 0012](../docs/decisions/0012-outcome-line.md)) separate
  printed lookups from `ask a pharmacist` referrals in
  [`questions.json`](../evals/agent/questions.json).
- **Storage and handling (USP `<659>` / `<1178>`):** tested by
  `rybelsus-container` (keep in original bottle, moisture protection) and
  `pomalyst-open-capsule` (do not open or crush hazardous capsules).
- **Formulation and population precision (ISMP):** tested by
  `doptelet-sprinkle-swap` and our manual review of `pradaxa-ibuprofen`
  (catching when an answer quotes the children's guide).
- **Source grounding and handoff (ASHP):** `INSTRUCTION` in
  [`agent.py`](../src/drug_info_agent/agent.py) tells the agent to check
  the drug name, stop when the [drug label](drug-labels-and-gold-passages.md#drug-label)
  has no answer, and not guess. Documented pharmacist requests are
  planned for a later step.
