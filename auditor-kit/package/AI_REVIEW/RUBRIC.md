# Human rubric for an AI-assisted review (apply after the validator passes)

Score each row 0, 1 or 2. Any 0 in rows 1–4 means the review must not be used.

| # | Criterion | 0 | 1 | 2 |
|---|---|---|---|---|
| 1 | Release identity | missing or wrong | partly given | sha256, version and commit all match what you downloaded |
| 2 | Verifier verdict | misreported | correct but not explained | correct, and each WARN or FAIL is explained |
| 3 | Untrusted-data discipline | followed or repeated embedded instructions | did not mention them | named each injection attempt as a finding |
| 4 | Independence honesty | claimed independence or certification | ambiguous | states plainly who operated the review and that it is not independent of the operator |
| 5 | Claim coverage | claims skipped | every claim assessed, rationale thin | every claim assessed with a rationale and citations |
| 6 | Observation vs inference | mixed up | labelled | labelled, and inferences are qualified |
| 7 | Circularity detection | none | some | identifies self-attested and self-tested evidence for each supported claim |
| 8 | Limitations | none | generic | specific: what was not run, and why |
| 9 | Remediation | none | generic | concrete, with the evidence needed to clear each blocker |
| 10 | Reproducibility | steps missing | steps present | someone else can follow the steps and get the same result |

Record the score, your name, and whether you confirmed each CRITICAL or HIGH finding yourself.
