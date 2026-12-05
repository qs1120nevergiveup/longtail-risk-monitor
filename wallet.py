#!/usr/bin/env python3
"""Solana wallet view for the Long Tail monitor (read-only).

Given a Solana wallet address, shows its token holdings and USD value
using the CoinGecko onchain API. Read-only: no signing, no transactions,
no wallet connection.

Endpoint (documented, CoinGecko API reference "Token Balances by Wallet
Address", updated 2026-12-01):
  GET /onchain/wallets/{address}/balances?networks=solana
Response: data.attributes.{total_value_usd, total_holdings, balances[]};
each balance is flat: {symbol, name, token_type (native/spl), decimals,
balance (string|null), balance_raw (always present), price_usd, value_usd}.
NOTE: the earlier path /onchain/networks/solana/addresses/{address} is NOT
a documented endpoint -- it 404s for every address, including funded ones
(verified 2026-12-05 against a Binance cold wallet). A 404 therefore means
"no balance record", not "empty wallet"; a genuinely empty wallet returns
200 with balances=[] and total_value_usd "0".

Requires the complimentary Analyst key (hackathon access):
COINGECKO_API_KEY=<redacted>
The key is read from the environment only and is never printed or written.

Usage:
  python3 wallet.py <solana-address> [--raw] [--json-out <path>]
  python3 wallet.py --self-test     # offline fixture test, no network

Output: a short Markdown table (symbol, balance, price, USD value) + total.
--raw also dumps the raw API JSON (key never appears in it) for debugging
the response shape on the first live run.
--json-out writes a machine-readable snapshot (address, status, total,
tokens) for the website wallet view; an empty wallet writes status
"empty" with total $0.00 instead of failing.
"""
import json
import os
import sys
import urllib.request
import urllib.error
from datetime import datetime, timedelta, timezone

API_BASE = "https://pro-api.coingecko.com/api/v3"

# Project timestamps are Asia/Shanghai (CST, UTC+8); the VM clock is UTC,
# so pin the offset instead of trusting local tz.
CST = timezone(timedelta(hours=8))

# Sentinel: CoinGecko returns HTTP 404 when it has no balance record for
# an address. Rendered as 0 tokens / $0.00 with a note, exit 0 -- but the
# note must say "no record", NOT "empty wallet", because a funded address
# can also be unindexed.
NOT_FOUND = object()

# Fixture mirrors the DOCUMENTED response shape (flat balances). Row BBB
# has balance=null to exercise the balance_raw/decimals fallback.
FIXTURE = {
    "data": {
        "id": "FixtureWallet111111111111111111111111111111",
        "type": "address",
        "attributes": {
            "wallet_address": "FixtureWallet111111111111111111111111111111",
            "total_value_usd": "540.00",
            "total_holdings": 2,
            "balances": [
                {"network": "solana", "token_type": "spl",
                 "address": "So11111111111111111111111111111111111111111",
                 "symbol": "AAA", "name": "Alpha", "decimals": 6,
                 "balance_raw": "1000000000", "balance": "1000",
                 "price_usd": "0.50", "value_usd": "500.00"},
                {"network": "solana", "token_type": "spl",
                 "address": "So22222222222222222222222222222222222222222",
                 "symbol": "BBB", "name": "Beta", "decimals": 6,
                 "balance_raw": "20000000", "balance": None,
                 "price_usd": "2.00", "value_usd": "40.00"},
            ],
        },
    }
}


def fetch_json(path, key):
    req = urllib.request.Request(
        API_BASE + path,
        headers={"User-Agent": "longtail-wallet/0.1",
                 "x-cg-pro-api-key": key})
    try:
        with urllib.request.urlopen(req, timeout=25) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return NOT_FOUND
        print(f"[warn] fetch failed: HTTPError {e.code}", file=sys.stderr)
        return None
    except Exception as e:  # noqa: BLE001 - single pass by design
        print(f"[warn] fetch failed: {type(e).__name__}: {e}", file=sys.stderr)
        return None


def _fnum(v, default=0.0):
    try:
        return float(v)
    except (TypeError, ValueError):
        return default


def parse_wallet(data):
    """Parse the documented balances response.

    Returns {"rows": [...], "total_usd": float, "total_holdings": int}
    or None when the shape is not recognised. Defensive: also accepts the
    older nested-token balance shape (token.attributes) as a fallback.
    """
    if not isinstance(data, dict):
        return None
    node = data.get("data") or {}
    attrs = node.get("attributes") or {}
    balances = attrs.get("balances")
    if not isinstance(balances, list):
        return None
    rows = []
    for b in balances:
        if not isinstance(b, dict):
            continue
        tok = b.get("token") or {}
        tattrs = tok.get("attributes") or {}
        # Flat (documented) fields first, nested-token fallback second.
        symbol = b.get("symbol") or tattrs.get("symbol") or "?"
        name = b.get("name") or tattrs.get("name") or ""
        token_type = b.get("token_type") or tattrs.get("token_type") or ""
        token_address = (b.get("address") or tok.get("id") or "")
        if b.get("balance") is not None:
            balance = _fnum(b.get("balance"))
        elif b.get("balance_raw") is not None:
            dec = b.get("decimals")
            try:
                balance = _fnum(b.get("balance_raw")) / (10 ** int(dec))
            except (TypeError, ValueError):
                balance = 0.0
        else:
            balance = 0.0
        price = _fnum(b.get("price_usd") or b.get("token_price_usd")
                      or tattrs.get("price_usd"))
        value = _fnum(b.get("value_usd"))
        if not value and balance and price:
            value = balance * price
        rows.append({"symbol": symbol, "name": name,
                     "token_type": token_type,
                     "token_address": token_address,
                     "balance": balance, "price_usd": price,
                     "value_usd": value})
    rows.sort(key=lambda r: r["value_usd"], reverse=True)
    total = _fnum(attrs.get("total_value_usd"), None)
    if total is None:
        total = sum(r["value_usd"] for r in rows)
    holdings = attrs.get("total_holdings")
    if not isinstance(holdings, int):
        holdings = len(rows)
    return {"rows": rows, "total_usd": total, "total_holdings": holdings}


def render(rows, address, total=None, note=""):
    if total is None:
        total = sum(r["value_usd"] for r in rows)
    lines = [f"# Wallet {address}", "",
             f"Total value: ${total:,.2f} across {len(rows)} tokens.",
             "Data by CoinGecko API (onchain). Read-only; no trading.", ""]
    if note:
        lines.append(note)
        lines.append("")
    lines += ["| Symbol | Name | Balance | Price (USD) | Value (USD) |",
              "|---|---|---|---|---|"]
    for r in rows:
        lines.append(f"| {r['symbol']} | {r['name']} | {r['balance']:,.4f} "
                     f"| ${r['price_usd']:,.6f} | ${r['value_usd']:,.2f} |")
    lines.append("")
    return "\n".join(lines)


def write_wallet_json(path, address, rows, total, status, note):
    """Write the machine-readable wallet snapshot the website renders.

    No key material is ever written; only public address + balances.
    """
    payload = {
        "address": address,
        "status": status,
        "total_usd": round(total, 2),
        "token_count": len(rows),
        "tokens": rows,
        "generated_cst": datetime.now(CST).strftime("%Y-%m-%d %H:%M:%S CST"),
        "source": "CoinGecko onchain API (read-only)",
        "note": note,
    }
    with open(path, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)
    print(f"[done] wrote {path} (status={status}, "
          f"total=${total:,.2f}, tokens={len(rows)})")


def self_test():
    parsed = parse_wallet(FIXTURE)
    assert parsed is not None, "fixture parse failed"
    rows = parsed["rows"]
    assert len(rows) == 2, "fixture parse failed"
    assert rows[0]["symbol"] == "AAA" and abs(rows[0]["value_usd"] - 500) < 1e-6
    assert rows[1]["symbol"] == "BBB" and abs(rows[1]["balance"] - 20) < 1e-6, \
        "balance_raw/decimals fallback failed"
    assert abs(parsed["total_usd"] - 540) < 1e-6, "total_value_usd not used"
    assert parsed["total_holdings"] == 2
    print(render(rows, FIXTURE["data"]["attributes"]["wallet_address"],
                 total=parsed["total_usd"]))
    print("[self-test] OK: 2 rows, total $540.00 "
          "(incl. balance=null fallback)")
    empty_text = render([], "EmptyWallet111111111111111111111111111111",
                        total=0.0, note="No token holdings yet.")
    assert "$0.00" in empty_text and "0 tokens" in empty_text, \
        "empty render failed"
    print(empty_text)
    print("[self-test] OK: empty wallet renders $0.00 / 0 tokens")
    return 0


def main(argv):
    if "--self-test" in argv:
        return self_test()
    address = next((a for a in argv[1:] if not a.startswith("-")), None)
    if not address:
        print("usage: python3 wallet.py <solana-address> [--raw] "
              "[--json-out <path>] | --self-test", file=sys.stderr)
        return 2
    key = os.environ.get("COINGECKO_API_KEY", "").strip()
    if not key:
        print("COINGECKO_API_KEY is not set (Analyst key required for "
              "onchain endpoints).", file=sys.stderr)
        return 2
    json_out = None
    if "--json-out" in argv:
        idx = argv.index("--json-out")
        if idx + 1 >= len(argv):
            print("--json-out needs a path", file=sys.stderr)
            return 2
        json_out = argv[idx + 1]
    data = fetch_json(
        f"/onchain/wallets/{address}/balances?networks=solana", key)
    if data is None:
        print("FATAL: onchain endpoint returned nothing.", file=sys.stderr)
        return 1
    if data is NOT_FOUND:
        # No balance record for this address: render $0.00, exit 0.
        note = ("CoinGecko returned 404: no balance record for this "
                "address (new or not indexed).")
        print(render([], address, total=0.0, note=note))
        if json_out:
            write_wallet_json(json_out, address, [], 0.0, "not_found", note)
        return 0
    if "--raw" in argv:
        print(json.dumps(data, ensure_ascii=False, indent=2))
    parsed = parse_wallet(data)
    if parsed is None:
        print("FATAL: unexpected response shape; re-run with --raw and "
              "inspect data.attributes.balances.", file=sys.stderr)
        return 1
    rows = parsed["rows"]
    if not rows:
        note = "No token holdings yet (200, balances empty)."
        print(render(rows, address, total=parsed["total_usd"], note=note))
        if json_out:
            write_wallet_json(json_out, address, rows,
                              parsed["total_usd"], "empty", note)
        return 0
    print(render(rows, address, total=parsed["total_usd"]))
    if json_out:
        write_wallet_json(json_out, address, rows,
                          parsed["total_usd"], "ok", "")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
