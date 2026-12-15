import io, pandas as pd, core
H = ",".join(core.COLS) + "\n"
def fails(fn):
    try: fn()
    except ValueError: return True
    return False
df = core.load("data/server_logs.csv")
found = core.incidents(core.timeline(df))
def sent(service):
    return core.group_errors(core.facts(df, next(i for i in found if i["service"] == service))[0])
quiet = df.assign(level="INFO")
cases = [
 ("Sample CSV loads, 300+ rows", lambda: len(df) >= 300),
 ("Empty file rejected", lambda: fails(lambda: core.load(io.StringIO("")))),
 ("Wrong columns rejected", lambda: fails(lambda: core.load(io.StringIO("a,b\n1,2")))),
 ("Header only rejected", lambda: fails(lambda: core.load(io.StringIO(H)))),
 ("Log with no errors: no incidents", lambda: core.incidents(core.timeline(quiet)) == []),
 ("Payments spike detected", lambda: any(i["service"] == "payments" for i in found)),
 ("Auth spike detected", lambda: any(i["service"] == "auth" for i in found)),
 ("IP masked", lambda: "10.0." not in str(sent("payments")[0])),
 ("Email and fake API key masked", lambda: all(x not in str(sent("auth")[0]) for x in ["@example", "sk-FAKE"])),
 ("Max 20 grouped lines", lambda: len(core.group_errors(pd.DataFrame({"message": [f"err {c*3}" for c in "abcdefghijklmnopqrstuvwxy"]}))[0]) == 20),
 ("Invalid AI output rejected", lambda: fails(lambda: core.parse_ai("sorry"))),
]
log = "# Test log\n\n| # | Test input | Result |\n|---|---|---|\n"
for n, (name, fn) in enumerate(cases, 1):
    log += f"| {n} | {name} | {'Pass' if fn() else 'FAIL'} |\n"
log += """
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
"""
open("test-log.md", "w").write(log)
print(log); print(found)
