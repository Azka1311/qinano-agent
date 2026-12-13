#!/usr/bin/env python3
"""
Qinano Agent — demo: daily testnet summary + task check

Reads public data from the QMS Network Testnet 2 RPC and block explorer
(read-only, no keys, no signing) and turns it into a short, plain-language
daily summary, including whether today's testnet tasks (swap + liquidity
on QWAP) are already done for a wallet.

This is the data-collection layer of Qinano Agent: the agent checks the
network and the user's wallet, then reports back in chat. Inference
(OptimAI Router) and task execution (vAPI Network) plug in on top of this.

Usage:
    python3 qinano_demo.py [--address 0x...] [--save]

Defaults to the project wallet. Testnet QMS has no monetary value.
Standard library only — runs anywhere Python 3.9+ runs.
"""

import argparse
import http.client
import json
import os
import sys
import time
import urllib.request
from datetime import datetime, timezone, timedelta

RPC_URL = "https://rpc.testnet.qms.finance"
EXPLORER_API = "https://testnet.qmsscan.io/api/v2"
EXPECTED_CHAIN_ID = 19480  # QMS Testnet 2
DEFAULT_ADDRESS = "0xbce7c6f84d595F85cCf1D4278fc9cf7dcBcbd450"
WIB = timezone(timedelta(hours=7))
HEADERS = {
    "Content-Type": "application/json",
    "Accept-Encoding": "identity",
    "Connection": "close",
    "User-Agent": "qinano-agent-demo/0.2 (+https://github.com/Azka1311/qinano-agent)",
}


def http_json(url, payload=None, retries=4):
    """GET (payload=None) or POST JSON, with retries for flaky testnet infra."""
    last_err = None
    for attempt in range(retries + 1):
        try:
            data = json.dumps(payload).encode() if payload is not None else None
            req = urllib.request.Request(url, data=data, headers=HEADERS)
            with urllib.request.urlopen(req, timeout=20) as resp:
                try:
                    body = resp.read()
                except http.client.IncompleteRead as err:
                    # Some testnet RPCs close the connection mid-chunk even
                    # though the full JSON already arrived — use what we got.
                    body = err.partial
                text = body.decode(errors="replace").strip()
                if not text:
                    raise ValueError("empty response body")
                try:
                    return json.loads(text)
                except json.JSONDecodeError:
                    # Tolerate stray bytes around the JSON object.
                    start, end = text.find("{"), text.rfind("}")
                    if start == -1 or end <= start:
                        raise
                    return json.loads(text[start:end + 1])
        except Exception as err:  # network hiccup, chunked-encoding quirk, ...
            last_err = err
            if attempt < retries:
                time.sleep(1.5 * (attempt + 1))
    raise RuntimeError(f"request to {url} failed: {last_err}")


def rpc(method, params):
    data = http_json(RPC_URL, {"jsonrpc": "2.0", "id": 1, "method": method, "params": params})
    if "error" in data:
        raise RuntimeError(f"RPC error on {method}: {data['error']}")
    return data["result"]


def get_block(number):
    return rpc("eth_getBlockByNumber", [hex(number), False])


def wallet_activity(address, now):
    """Today's transactions for the wallet, from the public explorer API."""
    data = http_json(f"{EXPLORER_API}/addresses/{address}/transactions")
    items = data.get("items", [])
    today = now.date()
    todays = []
    for tx in items:
        ts_raw = tx.get("timestamp")
        if not ts_raw:
            continue
        ts = datetime.fromisoformat(ts_raw.replace("Z", "+00:00")).astimezone(WIB)
        if ts.date() == today:
            todays.append((ts, tx))
    return items, todays


def task_status(todays):
    """QMS daily streak tasks: one swap + one liquidity add on QWAP."""
    methods = [(tx.get("method") or "").lower() for _, tx in todays]
    swap_done = any("swap" in m for m in methods)
    liquidity_done = any("liquidity" in m for m in methods)
    return swap_done, liquidity_done


def main():
    parser = argparse.ArgumentParser(description="Qinano Agent daily testnet summary (QMS Testnet 2)")
    parser.add_argument("--address", default=DEFAULT_ADDRESS, help="Wallet address to check (read-only)")
    parser.add_argument("--save", action="store_true", help="Also save the summary to summaries/YYYY-MM-DD.md")
    args = parser.parse_args()

    now = datetime.now(WIB)

    # --- Network status (RPC) ---
    chain_id = int(rpc("eth_chainId", []), 16)
    latest_number = int(rpc("eth_blockNumber", []), 16)
    latest = get_block(latest_number)
    latest_ts = int(latest["timestamp"], 16)
    tx_count = len(latest.get("transactions", []))

    # Average block time is nice-to-have: if the RPC flakes on the older
    # block lookup, report the rest instead of failing the whole summary.
    span = 0
    avg_block_time = None
    for back in (100, 50, 10):
        try:
            older = get_block(max(0, latest_number - back))
            span = latest_number - int(older["number"], 16)
            if span > 0:
                avg_block_time = (latest_ts - int(older["timestamp"], 16)) / span
            break
        except RuntimeError:
            continue

    gas_price_gwei = int(rpc("eth_gasPrice", []), 16) / 1e9
    balance_qms = int(rpc("eth_getBalance", [args.address, "latest"]), 16) / 1e18
    block_age = int(now.timestamp()) - latest_ts
    chain_note = "as expected" if chain_id == EXPECTED_CHAIN_ID else f"WARNING: expected {EXPECTED_CHAIN_ID}"

    # --- Wallet activity + task check (explorer) ---
    try:
        all_txs, todays = wallet_activity(args.address, now)
        explorer_ok = True
    except RuntimeError:
        all_txs, todays, explorer_ok = [], [], False
    swap_done, liquidity_done = task_status(todays)

    lines = [
        "# Qinano Agent — Daily Testnet Summary",
        "",
        f"**Date:** {now.strftime('%d %B %Y, %H:%M')} WIB",
        f"**Network:** QMS Testnet 2 (chain ID {chain_id}, {chain_note})",
        "",
        "## Network status",
        f"- Latest block: **{latest_number:,}** (mined ~{block_age}s ago, {tx_count} tx in block)",
        (
            f"- Average block time (last {span} blocks): **{avg_block_time:.1f}s**"
            if avg_block_time is not None
            else "- Average block time: unavailable (RPC flaked on older-block lookup)"
        ),
        f"- Gas price: **{gas_price_gwei:.4f} gwei** (paid in test QMS)",
        "",
        "## Wallet check (read-only)",
        f"- Address: `{args.address}`",
        f"- Balance: **{balance_qms:.6f} test QMS** (testnet tokens have no monetary value)",
    ]

    if explorer_ok:
        lines.append(f"- Transactions today: **{len(todays)}**")
        for ts, tx in sorted(todays):
            method = tx.get("method") or "transfer"
            status = tx.get("status") or "?"
            lines.append(f"  - {ts.strftime('%H:%M')} WIB · `{method}` · {status} · `{tx['hash'][:10]}…`")
        lines += [
            "",
            "## Today's tasks",
            f"- [{'x' if swap_done else ' '}] Swap on QWAP",
            f"- [{'x' if liquidity_done else ' '}] Add liquidity on QWAP",
        ]
        if swap_done and liquidity_done:
            lines.append("- ✅ Daily tasks complete — streak safe for today.")
        else:
            missing = []
            if not swap_done:
                missing.append("a swap")
            if not liquidity_done:
                missing.append("a liquidity add")
            lines.append(f"- ⏳ Still missing: {' and '.join(missing)} — do it on https://testnet.qwap.xyz")
            if balance_qms < 0.1:
                lines.append("- Balance is low — claim test QMS first: https://faucet.testnet.qms.finance")
        lines.append("- Also check the QMS Discord announcements for today's Quanta challenge.")
    else:
        lines += [
            "",
            "## Today's tasks",
            "- Explorer API unreachable right now — task check skipped, network data above is live.",
        ]

    lines += [
        "",
        "---",
        "*Generated by Qinano Agent demo — public RPC + explorer data only, no keys, no signing.*",
    ]
    summary = "\n".join(lines)
    print(summary)

    if args.save:
        os.makedirs("summaries", exist_ok=True)
        path = os.path.join("summaries", now.strftime("%Y-%m-%d") + ".md")
        with open(path, "w") as f:
            f.write(summary + "\n")
        print(f"\nSaved to {path}", file=sys.stderr)


if __name__ == "__main__":
    main()
