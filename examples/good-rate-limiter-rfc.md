---
title: "RFC-042: Multi-Region Token Bucket Rate Limiter"
author: "Platform Infrastructure Team"
status: "review"
date: "2026-12-10"
---

# RFC-042: Multi-Region Token Bucket Rate Limiter

## Context & Goals
API gateway abuse bursts caused p99 latency spikes above 480ms last quarter. This RFC introduces a distributed token-bucket rate limiter targeting 45,000 peak QPS with p99 decision overhead under 4ms and 99.95% availability.

## Non-Goals / Out of Scope
- Replacing billing quotas or subscription entitlements (handled asynchronously by the billing ledger).
- Deep packet inspection or WAF bot challenges (handled at Cloudflare edge).

## Architecture & Data Flow
Edge workers invoke a regional Redis cluster using an atomic Lua token-bucket script. At 45k QPS and 2 KB per request payload, peak ingress bandwidth is roughly 720 Mbps across 3 availability zones.

```mermaid
flowchart LR
  Client --> Edge[Edge Gateway]
  Edge --> Redis[(Regional Redis Lua)]
  Edge --> Origin[Core API]
```

## Failure Modes & Rollback
If regional Redis is unreachable for >150ms, the gateway fails open using an in-memory per-node token bucket (20% tighter burst cap) and triggers PagerDuty SEV-2. Rollback is a single feature flag (`rate_limiter_v2_enabled=false`) reverting within 15 seconds.

## Observability & SLOs
Track `ratelimit_decision_latency_ms` (p50/p95/p99), `ratelimit_reject_total`, and `ratelimit_fail_open_total`. Alert if p99 exceeds 5ms for 3 consecutive minutes or fail-open rate exceeds 0.5%.

## Security & Privacy
Rate-limit keys hash IP + API key prefix using HMAC-SHA256 with rotating daily salts; zero raw PII or bearer tokens are stored in Redis memory.

## Alternatives Considered
- **Fixed-window counter:** Rejected due to 2x boundary burst spikes at minute edges.
- **Centralized Postgres counter:** Rejected because synchronous writes cap around 5,000 QPS and add >12ms p99 latency.
