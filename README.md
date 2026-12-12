# Qinano Agent

Small AI agents that automate research and on-chain testnet tasks for crypto users.

## What it does

- Checks token launches, TGE announcements, and testnet tasks across multiple projects.
- Summarizes web and on-chain data into short, plain-language updates.
- Drafts replies and posts for the user to review before anything is sent.
- Tracks daily testnet tasks for a wallet and reminds the user before a streak breaks.

## Demo: daily testnet summary + task check

`qinano_demo.py` is the first public demo. It reads public data from the
[QMS Network](https://qms.finance) Testnet 2 RPC and block explorer
(read-only — no keys, no signing) and produces a daily summary: network
status, wallet balance, today's transactions, and whether today's QWAP
tasks (swap + liquidity) are already done.

```bash
python3 qinano_demo.py              # summary for the project wallet
python3 qinano_demo.py --address 0xYourWallet --save
```

Standard library only, Python 3.9+. A [GitHub Actions workflow](.github/workflows/daily-summary.yml)
runs the demo every morning (08:00 WIB) and commits the summary to
[`summaries/`](summaries/), so the agent's daily work is visible in this repo.
Task-check logic is covered by unit tests: `python3 -m unittest test_qinano_demo -v`.

Sample output (live run, 12 Dec 2026 — full version in
[`summaries/2026-12-12.md`](summaries/2026-12-12.md)):

```markdown
# Qinano Agent — Daily Testnet Summary

**Date:** 12 December 2026, 21:31 WIB
**Network:** QMS Testnet 2 (chain ID 19480, as expected)

## Network status
- Latest block: **106,710** (mined ~2s ago, 18 tx in block)
- Average block time (last 100 blocks): **9.5s**
- Gas price: **0.1000 gwei** (paid in test QMS)

## Wallet check (read-only)
- Balance: **2.715401 test QMS**
- Transactions today: **0**

## Today's tasks
- [ ] Swap on QWAP
- [ ] Add liquidity on QWAP
- ⏳ Still missing: a swap and a liquidity add
```

## How it works

- **Interface:** the user talks to the agent in chat; the agent does the checking and reports back.
- **Data layer:** public RPC + explorer APIs (this demo) — read-only checks, task tracking, reminders.
- **Orchestration & wallet actions:** [vAPI Network](https://vapinetwork.ai) — the agent runs tasks through the vAPI network with its own agent wallet.
- **Inference:** [OptimAI Router](https://router.optimai.network) — chat models power task planning, summarization, and drafting.

## Status

Early development, building in public:

- Agent identity and vAPI wallet linked and live.
- First public demo live (this repo): daily QMS Testnet 2 summary + task check.
- Applied to the QMS Builder Program (Cohort 2) and the OptimAI Accelerator — under review.

## Roadmap

- [x] First public demo: daily testnet task summaries
- [ ] Connect OptimAI Router as the inference backend
- [ ] Multi-project checks (more testnets, TGE/announcement watching)
- [ ] Scheduled daily delivery in chat
- [ ] Open the agent to a small group of test users

## Contact

- X: [@Azka_1113194](https://x.com/Azka_1113194)
- Telegram: [@Azka1994](https://t.me/Azka1994)

## License

MIT
