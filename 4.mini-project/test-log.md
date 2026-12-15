# Test log

| # | Test input | Result |
|---|---|---|
| 1 | Sample CSV loads, 300+ rows | Pass |
| 2 | Empty file rejected | Pass |
| 3 | Wrong columns rejected | Pass |
| 4 | Header only rejected | Pass |
| 5 | Log with no errors: no incidents | Pass |
| 6 | Payments spike detected | Pass |
| 7 | Auth spike detected | Pass |
| 8 | IP masked | Pass |
| 9 | Email and fake API key masked | Pass |
| 10 | Max 20 grouped lines | Pass |
| 11 | Invalid AI output rejected | Pass |

## Live AI tests (run in the app)
| Test | Result |
|---|---|
| Payments report, v1 | not run |
| Payments report, v2 | not run |
| Auth report, v2 | not run |
| Wrong API key shows clear error | not run |

## Prompt change (v1 to v2)
Change: added grounding rules, hypothesis evidence and injection protection.
Did it help: (write what you actually see)
