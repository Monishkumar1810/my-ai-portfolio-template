import json, re
import pandas as pd

COLS = ["timestamp", "service", "level", "status_code", "response_ms", "message"]
PATTERNS = [
    (r"\b[\w.+-]+@[\w-]+\.[\w.-]+\b", "<EMAIL>"),
    (r"\b(?:\d{1,3}\.){3}\d{1,3}\b", "<IP>"),
    (r"\beyJ[\w-]+\.[\w-]+\.[\w-]+", "<TOKEN>"),
    (r"(?i)\bbearer\s+[\w.\-=]+", "<TOKEN>"),
    (r"\b(?:sk|gsk|ghp|pk)[-_][\w-]{8,}", "<TOKEN>"),
    (r"(?i)\b(?:api[_-]?key|token|secret|password)\s*[=:]\s*(?!<)\S+", "<TOKEN>"),
]

def mask(text):
    total = 0
    for pattern, repl in PATTERNS:
        text, n = re.subn(pattern, repl, str(text))
        total += n
    return text, total

def load(file):
    try:
        df = pd.read_csv(file)
    except pd.errors.EmptyDataError:
        raise ValueError("The file is empty.")
    except (pd.errors.ParserError, UnicodeDecodeError):
        raise ValueError("This is not a readable CSV file.")
    df.columns = df.columns.str.strip().str.lower()
    missing = [c for c in COLS if c not in df.columns]
    if missing:
        raise ValueError("Missing columns: " + ", ".join(missing))
    df["timestamp"] = pd.to_datetime(df["timestamp"], errors="coerce")
    for c in ["status_code", "response_ms"]:
        df[c] = pd.to_numeric(df[c], errors="coerce")
    df["level"] = df["level"].astype(str).str.upper().str.strip()
    df = df.dropna(subset=["timestamp", "service"])
    if df.empty:
        raise ValueError("No rows with a valid timestamp and service.")
    return df

def timeline(df, min_errors=5):
    d = df.assign(window=df["timestamp"].dt.floor("15min"), err=df["level"].eq("ERROR"))
    t = d.pivot_table(index="window", columns="service", values="err", aggfunc="sum")
    t = t.reindex(pd.date_range(t.index.min(), t.index.max(), freq="15min")).fillna(0)
    t = t.rename_axis("window").reset_index().melt("window", var_name="service", value_name="errors")
    g = t.groupby("service")["errors"]
    threshold = (g.transform("median") * 3).clip(lower=min_errors)
    return t.assign(spike=t["errors"] >= threshold)

def incidents(t):
    s = t[t["spike"]].sort_values(["service", "window"])
    if s.empty:
        return []
    step = pd.Timedelta("15min")
    new = s["service"].ne(s["service"].shift()) | s["window"].diff().ne(step)
    out = s.groupby(new.cumsum()).agg(service=("service", "first"), start=("window", "min"),
                                      end=("window", "max"), peak=("errors", "max"))
    out["end"] += step
    return out.sort_values("start").to_dict("records")

def facts(df, inc):
    d = df[(df["service"] == inc["service"]) & (df["timestamp"] >= inc["start"]) & (df["timestamp"] < inc["end"])]
    e = d[d["level"] == "ERROR"]
    avg = lambda x: "n/a" if pd.isna(x) else round(float(x))
    return e, {
        "service": mask(inc["service"])[0], "start": str(inc["start"]), "end": str(inc["end"]),
        "total_requests": len(d), "errors": len(e),
        "error_rate_pct": round(100 * len(e) / max(len(d), 1), 1),
        "peak_errors_per_15min": int(inc["peak"]),
        "avg_response_ms": avg(d["response_ms"].mean()),
        "status_codes": {str(int(k)): int(v) for k, v in e["status_code"].value_counts().items()},
    }

def group_errors(errors, limit=20):
    """Mask first, group by message template, keep one sample per group."""
    if errors.empty:
        return [], 0
    masked = errors["message"].fillna("(no message)").map(mask)
    m = pd.DataFrame({"msg": masked.str[0].str.replace(r"\s+", " ", regex=True).str[:200]})
    m["key"] = m["msg"].str.replace(r"\b[0-9a-f]{8,}\b|\d+", "#", regex=True)
    g = m.groupby("key")["msg"].agg(["first", "size"]).sort_values("size", ascending=False).head(limit)
    return [f"[x{n}] {s}" for s, n in zip(g["first"], g["size"])], int(masked.str[1].sum())

def parse_ai(text):
    try:
        data = json.loads(re.search(r"\{.*\}", text or "", re.S).group())
        assert all(isinstance(data[k], str) and data[k].strip() for k in ["summary", "impact"])
        for k in ["hypotheses", "next_steps"]:
            assert isinstance(data[k], list) and data[k]
    except Exception:
        raise ValueError("The AI returned invalid output. Please try again.")
    return data

def report(f, lines, ai):
    bullets = lambda x, p="": "\n".join(f"- {p}{i}" for i in x)
    codes = ", ".join(f"{k} ({v})" for k, v in f["status_codes"].items()) or "n/a"
    return f"""# Post-Incident Report: {f['service']}

## 1. Summary
{ai['summary']}

## 2. When and where
- Service: {f['service']}
- Window: {f['start']} to {f['end']}

## 3. Impact
{ai['impact']}

| Metric | Value |
|---|---|
| Requests | {f['total_requests']} |
| Errors | {f['errors']} |
| Error rate | {f['error_rate_pct']}% |
| Peak errors / 15 min | {f['peak_errors_per_15min']} |
| Avg response (ms) | {f['avg_response_ms']} |
| Status codes | {codes} |

## 4. Error groups (masked)
```
{chr(10).join(lines)}
```

## 5. Likely causes (hypotheses, not confirmed)
{bullets(ai['hypotheses'], 'Hypothesis: ')}

## 6. Next steps
{bullets(ai['next_steps'])}
"""
