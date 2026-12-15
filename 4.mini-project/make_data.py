import random
import pandas as pd
random.seed(35)
start = pd.Timestamp("2026-12-01 08:00")
services = ["auth", "payments", "search"]
rows = []
def add(sec, svc, level, code, ms, msg):
    rows.append([start + pd.Timedelta(seconds=sec), svc, level, code, ms, msg])
for _ in range(400):
    level = random.choices(["INFO", "WARN", "ERROR"], [85, 11, 4])[0]
    code, msg = {"INFO": (200, "Request completed"), "WARN": (429, "Slow response"),
                 "ERROR": (500, "Unhandled exception in request handler")}[level]
    add(random.randrange(6 * 3600), random.choice(services), level, code, random.randint(40, 400), msg)
for _ in range(45):
    add(random.randrange(7200, 8900), "payments", "ERROR", 504, random.randint(3000, 8000),
        f"DB connection timeout after {random.randint(3000, 8000)}ms host 10.0.{random.randint(1,9)}.{random.randint(1,250)}")
for _ in range(30):
    add(random.randrange(14400, 15300), "auth", "ERROR", 401, random.randint(200, 900),
        random.choice(["Token validation failed for user test.user@example.com",
                       "Upstream rejected api_key=sk-FAKE1234567890abcdef"]))
pd.DataFrame(rows, columns=["timestamp","service","level","status_code","response_ms","message"]).sort_values("timestamp").to_csv("data/server_logs.csv", index=False)
