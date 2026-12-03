---
name: quota-aware-router
description: Choose which free-tier LLM provider to use for each task so inference stays at $0. Light tasks go to Cloudflare Workers AI; heavy tasks go to OpenRouter models marked ":free", then larger Cloudflare models as backup. Use before delegating work to a model, when a provider returns 429/quota errors, or when planning a batch of LLM calls.
---

# Quota-Aware Router

Goal: spend $0. Pick the cheapest lane that can do the job, and never touch a paid model unless the user approves.

## Tiers
| Tier | Tasks | Lane |
|---|---|---|
| Light | classify, tag, route, short summary, extract fields, yes/no checks | Cloudflare Workers AI (small instruct model) |
| Heavy | long-context reading, multi-step reasoning, tool-calling chains, drafting | the `heavy` group: DeepSeek flash, **paid** from a prepaid balance; free lanes exist only as its fallbacks (`heavy-free`, then `heavy-backup`) |
| Judgment | irreversible actions, money, security, ambiguous goals | Stop. Ask the user; a paid model is a manual choice |

Pick concrete model IDs from each provider's current model list at call time. Do not rely on remembered IDs.

When the platform router is running (`http://127.0.0.1:4000/v1`), do not choose providers yourself: ask for the model group `light`, `heavy` or `coder`. Do not assume those groups are free — `heavy` and `coder` bill, so the choice of group is a money decision:

- `light` — small Cloudflare Workers AI models, free tier, load-balanced.
- `heavy` — DeepSeek flash, **paid** from the prepaid balance. The default group for a normal session.
- `coder` — DeepSeek pro, **paid**, roughly four to six times the flash output price; hard tasks only.
- Fallback chains are `light → heavy-free → heavy-backup`, `heavy → heavy-free → heavy-backup`, `coder → heavy → heavy-free → heavy-backup`. `heavy-free` (OpenRouter `:free`) and `heavy-backup` (Cloudflare) are free but fire only after the paid lane fails or 429s, so they are not a way to make a paid group cheap.

Confirm the live mapping instead of trusting memory — read-only, and never print keys:

```bash
docker exec hermes-platform-inference-router-1 sh -c 'grep -v -i -E "api_key|master_key|token|secret" /app/config.yaml'
```

The provider-level steps below apply only when you call a provider directly.

## Procedure
1. Classify the task into a tier. When unsure, start one tier lighter and escalate on failure.
2. Check remaining quota for the lane before a batch (provider dashboard or API). Estimate cost: calls x tokens.
3. Run the call. Validate the output (format, required fields). A small model failing validation twice means escalate one tier.
4. On 429 or quota exhausted: do NOT retry in a tight loop. Back off, then fall to the next free lane in the same tier. If every free lane is exhausted, queue the task for after the reset or ask the user.
5. Only models whose ID ends in `:free` (or are listed as free by the provider) may be used. Refuse any model that would bill.
6. Log each call: lane, model, tokens, result, error. Keep the log outside git.

## Quota facts (unverified, from a public article, checked 2026-11-14)
- Cloudflare Workers AI free tier: about 10,000 neurons/day, resets 00:00 UTC.
- OpenRouter `:free` models: rate-limited, availability varies per model.
- OpenRouter `:free`: 20 requests/min and 50 requests/day until $10 of credit has been bought (1,000/day after). Checked 2026-11-23 from its docs.
- Nous Portal: API keys need funds or a subscription, so it is not a $0 lane (confirmed 2026-11-23).
- Cloudflare retires models without notice in the docs: 1b and 8b-fp8 returned 410 on 2026-11-23. Ping before trusting an ID.
- AMD Token Lab: trial, expires about 2026-12-14. Evaluation only.
Re-check these at the provider before relying on them. Update this section with a new date when you do.

## Pitfalls
- When asked "does chatting here cost money", answer from the live router mapping, not from the tier table: on this deployment a normal conversation runs on `heavy`, which is paid DeepSeek, so idle chat and repeated pings spend the prepaid balance.
- Every chat turn resends the whole conversation, so the cost of a long thread grows on its own. Offering a fresh session (or the free `light` group for casual chat) is the honest answer, not a cheap-model switch mid-conversation.
- Free models change names or disappear. Re-list models periodically.
- Free tiers may log or train on prompts. Never send secrets or personal data.
- Unattended loops on a lane that can bill are the main way to lose money. Cap iterations.

## Verification
- Every call in the log used a free lane.
- No retry storm: no more than 3 attempts per task per lane.
