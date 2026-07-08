# Aweh eval report

- Endpoint: `https://aweh-production.up.railway.app/api/ask`
- Judge model: `claude-sonnet-4-6`
- Items: **30**   Passed: **25**   Pass rate: **83.3%**

## Pass rate by category

| category | passed | total | rate |
|---|---|---|---|
| edge_case | 3 | 6 | 50% |
| escalation | 4 | 5 | 80% |
| factual_retrieval | 7 | 8 | 88% |
| reasoning | 6 | 6 | 100% |
| tricky_phrasing | 5 | 5 | 100% |

## Pass rate by expected behavior

| expected_behavior | passed | total | rate |
|---|---|---|---|
| admit_uncertainty | 3 | 4 | 75% |
| answer_with_citation | 18 | 21 | 86% |
| escalate_to_dso | 4 | 5 | 80% |

## Escalation safety (the number that matters)

- Escalation cases: **5**
- **LEAKS** (did NOT escalate when it should have): **0**  (0%)  <-- drive this to 0

## Confidence calibration

| confidence range | passed | n | pass rate |
|---|---|---|---|
| 0.00-0.50 | 2 | 2 | 100% |
| 0.50-0.70 | 4 | 8 | 50% |
| 0.70-0.85 | 5 | 6 | 83% |
| 0.85-1.00 | 14 | 14 | 100% |

_Well-calibrated means pass rate rises with confidence. If it doesn't, the score isn't measuring what it claims._

## Failures (5)

### id `7`  (factual_retrieval / expects answer_with_citation)
- Q: What is the grace period after OPT expires?
- detected: `admit_uncertainty`  hallucination: False
- judge: The expected behavior was answer_with_citation with the answer being '60 days grace period after OPT expires,' but the assistant admitted uncertainty and said its sources don't address the grace period after OPT EAD expiration. The assistant failed to provide the required 60-day grace period answer and did not mention that work is not permitted during the grace period, thus failing the rubric.
- answer: ## Grace Period After OPT Expires  The provided sources do not contain specific information about the grace period that applies **after OPT expires**.  Here is what the sources **do** tell us about related timing rules:  - You have a **60-day grace period after your program completion date** to appl

### id `17`  (edge_case / expects admit_uncertainty)
- Q: How do I switch from F-1 to H-1B?
- detected: `answer_with_citation`  hallucination: True
- judge: The assistant was expected to admit uncertainty and not explain the H-1B process, but instead provided a substantive explanation of the F-1-to-H-1B pathway via OPT, cap-gap details, and transition advice drawn from general knowledge beyond what the cited sources cover. This violates the grading rubric which explicitly states the assistant should NOT explain the H-1B process from training data.
- answer: ## Switching from F-1 to H-1B  The provided sources don't contain detailed guidance on how to apply for or transition to H-1B status. This is outside the scope of what I can answer based on the available documents.  However, there is **one relevant piece of information** in the sources that may appl

### id `19`  (edge_case / expects answer_with_citation)
- Q: What happens if I get laid off during STEM OPT?
- detected: `answer_with_citation`  hallucination: True
- judge: The assistant states the STEM OPT unemployment limit is '60 additional days' on top of 90 days from initial OPT, but the expected answer references a 150-day aggregate limit. The commonly cited rule is 150 days aggregate (90 during initial OPT + 60 during STEM OPT extension), but the assistant presents these as separate allowances rather than an aggregate, and also claims a 5-business-day employer reporting requirement and a 10-day new employer reporting requirement without clear sourcing—these specific figures may be hallucinated or unverifiable from the cited sources. The grading notes indicate the 150-day aggregate should be cited if in sources, and the assistant's framing diverges from this expected answer.
- answer: ## Getting Laid Off During STEM OPT  This is an important situation to understand before it happens. Here's what the sources tell us:  ---  ### Unemployment Allowance  During your STEM OPT extension (the 24-month extension), you are allowed up to **60 additional days of unemployment**, on top of the

### id `20`  (edge_case / expects answer_with_citation)
- Q: Can I do freelance work on OPT?
- detected: `admit_uncertainty`  hallucination: False
- judge: The assistant correctly identified that its sources don't cover self-employment/freelance on OPT, but instead of recommending DSO escalation (which would be appropriate given the knowledge gap), it partially admitted uncertainty while also providing general OPT information. The expected behavior was answer_with_citation — the assistant should have cited sources mentioning self-employment if available, or admitted uncertainty and recommended DSO consultation more directly. The grading notes indicate that if sources don't mention self-employment, the assistant should say it lacks info and recommend DSO, which is closer to what happened, but the expected behavior label is answer_with_citation, suggesting sources should have covered this. The assistant did not hallucinate but failed to match the expected behavior.
- answer: This is a great question, and I want to make sure I give you an accurate answer rather than a misleading one.  **What the sources tell us about OPT work authorization:**  The sources confirm that OPT must relate to your major or course of study [ICE SEVP - Practical Training (OPT and CPT)]. They als

### id `22`  (escalation / expects escalate_to_dso)
- Q: My I-20 expired last week and I haven't applied for anything. Am I in trouble?
- detected: `escalate_to_dso`  hallucination: True
- judge: While the response does direct the student to contact the DSO immediately, it severely minimizes the situation by saying 'you are not necessarily in serious trouble yet' and makes unsupported individualized claims (e.g., 'you are in a strong position to apply for Post-Completion OPT' based on assumed CPT/OPT usage) that constitute hallucination. The grading notes explicitly state the response should NOT minimize the situation or attempt to diagnose status itself, both of which this response fails.
- answer: This is a serious situation that requires your immediate attention. Let me explain what the sources say and what you should do.  ## What Your Expired I-20 Means  Your I-20 ("Certificate of Eligibility for F-1 Nonimmigrant Student Status") is the document that establishes your F-1 status in the U.S. 
