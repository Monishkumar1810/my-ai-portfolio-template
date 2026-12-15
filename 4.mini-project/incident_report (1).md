# Post-Incident Report: auth

## 1. Summary
Between 2026-12-01 12:00:00 and 2026-12-01 12:15:00 the auth service processed 35 requests, of which 30 resulted in 401 errors. Error groups show token validation failures and upstream API‑key rejections.

## 2. When and where
- Service: auth
- Window: 2026-12-01 12:00:00 to 2026-12-01 12:15:00

## 3. Impact
30 errors out of 35 requests (85.7% error rate) with average latency 431 ms; all errors returned 401.

| Metric | Value |
|---|---|
| Requests | 35 |
| Errors | 30 |
| Error rate | 85.7% |
| Peak errors / 15 min | 30 |
| Avg response (ms) | 431 |
| Status codes | 401 (30) |

## 4. Error groups (masked)
```
[x17] Token validation failed for user <EMAIL>
[x13] Upstream rejected api_key=<TOKEN>
```

## 5. Likely causes (hypotheses, not confirmed)
- Hypothesis: Token validation subsystem may be rejecting credentials: [x17] Token validation failed for user <EMAIL>
- Hypothesis: Upstream service may be rejecting the provided API key: [x13] Upstream rejected api_key=<TOKEN>
- Hypothesis: Possible configuration change causing all auth attempts to be unauthorized: [x17] Token validation failed for user <EMAIL>
- Hypothesis: Network or connectivity issue to upstream causing API‑key rejections: [x13] Upstream rejected api_key=<TOKEN>

## 6. Next steps
- Check recent configuration changes to the auth service, especially token validation settings
- Verify the validity and expiration of the API key used for upstream calls
- Inspect upstream service logs for matching rejection timestamps
- Test network connectivity and TLS handshake between auth and upstream
- Compare current latency and error metrics against historical baselines
