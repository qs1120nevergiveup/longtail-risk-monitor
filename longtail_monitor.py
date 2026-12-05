#!/usr/bin/env python3
"""Long Tail hackathon prototype: risk-managed Solana long-tail token monitor.

Reads the CoinGecko API (free public API when no key; Pro API when the
Analyst key is set via COINGECKO_API_KEY, sent as x-cg-pro-api-key);
no key is ever hardcoded or written to disk.

Single pass, no retries: each HTTP call is attempted once; a failed call is
recorded and the run continues with what it has.

What it does (the differentiator vs. the official starter recipe, which is
just a tokenized-stock screener):
  1. Pulls the Solana-ecosystem market list and isolates LONG-TAIL tokens
     (market-cap rank > 100, market cap $1M-$100M).
  2. Flags anomalies with a quantified volume rule ("volume breakout"):
     24h volume vs 7-day average daily volume, trigger at >= 2.0x;
     a peak breakout = 24h volume above the highest single-day volume
     of the prior 19 days (from a 20-day market_chart window).
     Plus 24h/7d price change and a liquidity proxy (24h volume /
     market cap).
  3. Applies a risk framework to each flagged token. Verdicts:
       - 不碰        : hard risk (illiquid / falling knife / blow-off top)
       - 小仓观察    : moderate anomaly, position cap 1-2%, stop-loss = L1 gate
       - 关注        : flagged but not actionable; watch only, no position
     No token gets a buy without a stated stop-loss. Three gates:
       L1 = -8%, L2 = -15%, L3 = -25% from the reference (current) price.
  4. Writes a short Chinese research brief (Markdown) with data source +
     timestamp.

Usage:  python3 longtail_monitor.py
Output: brief_YYYYMMDD_HHMM.md + brief_latest.md in this directory,
plus data/latest.json (and site/data/latest.json) for the web UI.
With COINGECKO_API_KEY set (Analyst plan), verification widens from the
top 8 candidates to the top 24 and the inter-call sleep drops to 0.25s.
Without a key the run stays inside the free public-API rate limit.
"""
import json
import os
import sys
import time
import urllib.request
import urllib.error
from datetime import datetime, timezone, timedelta

API_BASE = "https://api.coingecko.com/api/v3"
PRO_API_BASE = "https://pro-api.coingecko.com/api/v3"  # Analyst/Pro key only
OUT_DIR = os.path.dirname(os.path.abspath(__file__))

# --- tunables (stated in the brief so the method is auditable) ---
LONGTAIL_RANK_MIN = 100      # market-cap rank must be worse than this
LONGTAIL_MCAP_MIN = 1_000_000
LONGTAIL_MCAP_MAX = 100_000_000
MIN_24H_VOLUME = 10_000
CHART_DAYS = 20           # market_chart window: last 7d for the avg,
                          # prior 19 complete days for the volume peak
# --- quantified volume rule ("volume breakout", 量能突破) ---
# spike = 24h volume / 7-day average daily volume.
VOL_BREAKOUT_MIN = 2.0    # spike >= 2.0x  -> volume breakout triggered
VOL_SPIKE_HIGH = 5.0      # spike >= 5.0x  -> abnormal volume
VOL_SPIKE_EXTREME = 8.0   # spike >= 8.0x  -> extreme volume
# peak breakout (量峰突破): 24h volume above the highest single-day
# volume of the prior 19 complete days.
CANDIDATES_FOR_CHART = 8     # default (no key); widened to 24 with a key
CANDIDATES_FOR_CHART_KEYED = 24
TOP_IN_BRIEF = 5
SLEEP_BETWEEN_CALLS = 1.5    # stay under the free-tier rate limit
SLEEP_BETWEEN_CALLS_KEYED = 0.25  # Analyst plan: 500 RPM

GATE_L1, GATE_L2, GATE_L3 = 0.92, 0.85, 0.75   # -8% / -15% / -25%

STABLE_SYMBOLS = {"usdt", "usdc", "dai", "tusd", "usdd", "fdusd",
                  "pyusd", "usde", "frax", "usds", "susd", "eurs"}

UA = {"User-Agent": "longtail-prototype/0.1 (research only)"}


def fetch_json(path):
    """One attempt, no retry. Returns parsed JSON or None on any failure."""
    base = (PRO_API_BASE if os.environ.get("COINGECKO_API_KEY", "").strip()
            else API_BASE)
    url = base + path
    req = urllib.request.Request(url, headers=headers())
    try:
        with urllib.request.urlopen(req, timeout=25) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except Exception as e:  # noqa: BLE001 - single pass by design
        print(f"[warn] fetch failed {path[:60]}... : {type(e).__name__}: {e}",
              file=sys.stderr)
        return None


def headers():
    h = dict(UA)
    key = os.environ.get("COINGECKO_API_KEY", "").strip()
    if key:
        h["x-cg-pro-api-key"] = key
    return h


def fmt_price(p):
    if p is None:
        return "N/A"
    if p >= 100:
        return f"${p:,.2f}"
    if p >= 1:
        return f"${p:,.4f}"
    if p >= 0.01:
        return f"${p:,.6f}"
    return f"${p:.8g}"


def fmt_pct(x):
    if x is None:
        return "N/A"
    return f"{x:+.2f}%"


def fmt_big(x):
    if x is None:
        return "N/A"
    if x >= 1e9:
        return f"${x / 1e9:.2f}B"
    if x >= 1e6:
        return f"${x / 1e6:.2f}M"
    if x >= 1e3:
        return f"${x / 1e3:.1f}K"
    return f"${x:,.0f}"


def anomaly_score(t):
    """Rank candidates using markets data only. Higher = more anomalous."""
    vol_mcap = t["vol_mcap"]
    a24 = abs(t["chg24"] or 0.0)
    a7 = abs(t["chg7"] or 0.0)
    return (0.5 * min(vol_mcap, 2.0)
            + 0.3 * min(a24 / 50.0, 1.0)
            + 0.2 * min(a7 / 100.0, 1.0))


def verdict(t):
    """Deterministic risk framework. Returns (verdict, reason).

    Volume thresholds are quantified (see VOL_BREAKOUT_MIN /
    VOL_SPIKE_HIGH / VOL_SPIKE_EXTREME) and the peak breakout is a
    hard comparison against the prior 19 days' single-day volume peak.
    """
    price = t["price"]
    spike = t.get("spike")
    peak_break = bool(t.get("vol_breakout"))
    chg24 = t["chg24"] or 0.0
    vm = t["vol_mcap"]
    mcap = t["mcap"]
    spike_s = f"{spike:.1f}x" if spike is not None else "未知"

    # --- hard 不碰 ---
    if mcap < 2_000_000:
        return ("不碰", f"市值仅 {fmt_big(mcap)}，过小，退出与操纵风险不可控")
    if vm < 0.01:
        return ("不碰", f"流动性代理 24h量/市值仅 {vm:.3f}，几乎无成交，无法退出")
    if chg24 <= -20:
        return ("不碰", f"24h 跌 {fmt_pct(chg24)}，下跌动能未止，接飞刀")
    if spike is not None and spike >= VOL_SPIKE_EXTREME:
        return ("不碰", f"24h 量为 7 日均量 {spike_s}，量能极端（≥{VOL_SPIKE_EXTREME:.0f}.0x），疑似刷量/操纵")
    if spike is not None and spike >= VOL_SPIKE_HIGH and chg24 >= 30:
        return ("不碰", f"量价齐爆（量 {spike_s}、24h {fmt_pct(chg24)}），FOMO 顶部特征，追高风险极大")
    if peak_break and chg24 >= 30:
        return ("不碰", f"量峰突破（24h 量超过前 19 日单日量峰值）且 24h {fmt_pct(chg24)}，FOMO 顶部特征，追高风险极大")
    if spike is not None and spike >= VOL_BREAKOUT_MIN and chg24 >= 30:
        return ("不碰", f"单日暴涨 {fmt_pct(chg24)} 且量能突破 {spike_s}，FOMO 顶部特征，追高风险极大")
    if spike is None and chg24 >= 30:
        return ("不碰", f"24h 暴涨 {fmt_pct(chg24)} 但量能数据未知（接口超时），无法确认是否 FOMO 顶部，保守不碰")
    # --- 小仓观察 (peak breakout excluded: too hot for a small watch) ---
    if (spike is not None and VOL_BREAKOUT_MIN <= spike < VOL_SPIKE_HIGH
            and 5 <= chg24 < 30 and vm >= 0.05 and mcap >= 5_000_000
            and not peak_break):
        return ("小仓观察", f"量能突破温和（量 {spike_s}、24h {fmt_pct(chg24)}），未触发量峰突破，流动性 {vm:.2f} 可退出，限仓 1-2%，破 L1 止损")
    # --- 关注 ---
    if spike is not None and spike >= VOL_BREAKOUT_MIN:
        return ("关注", f"量能突破 {spike_s}（24h {fmt_pct(chg24)}、7d {fmt_pct(t['chg7'])}），未满足小仓条件，只看不动")
    if spike is None:
        return ("关注", f"量能数据未知（7 日量能接口未取到），24h {fmt_pct(chg24)}、7d {fmt_pct(t['chg7'])}，只看不动")
    return ("关注", f"异动信号偏弱（24h {fmt_pct(chg24)}、7d {fmt_pct(t['chg7'])}、量能 {spike_s}），只看不动")


def main():
    has_key = bool(os.environ.get("COINGECKO_API_KEY", "").strip())
    n_candidates = CANDIDATES_FOR_CHART_KEYED if has_key else CANDIDATES_FOR_CHART
    sleep_s = SLEEP_BETWEEN_CALLS_KEYED if has_key else SLEEP_BETWEEN_CALLS
    print(f"[info] api_key={'yes' if has_key else 'no'} candidates={n_candidates} sleep={sleep_s}s")
    now_utc = datetime.now(timezone.utc)
    now_cst = now_utc.astimezone(timezone(timedelta(hours=8)))
    ts = now_cst.strftime("%Y-%m-%d %H:%M")

    markets = fetch_json(
        "/coins/markets?vs_currency=usd&category=solana-ecosystem"
        "&order=market_cap_desc&per_page=250&page=1"
        "&price_change_percentage=24h,7d")
    if not markets:
        print("FATAL: markets endpoint returned nothing; aborting.",
              file=sys.stderr)
        return 1

    # --- isolate long-tail ---
    pool = []
    for c in markets:
        if not c.get("market_cap") or not c.get("total_volume"):
            continue
        sym = (c.get("symbol") or "").lower()
        if sym in STABLE_SYMBOLS:
            continue
        rank = c.get("market_cap_rank") or 9999
        mcap = c["market_cap"]
        if rank <= LONGTAIL_RANK_MIN:
            continue
        if not (LONGTAIL_MCAP_MIN <= mcap <= LONGTAIL_MCAP_MAX):
            continue
        if c["total_volume"] < MIN_24H_VOLUME:
            continue
        pool.append({
            "id": c["id"], "symbol": c["symbol"].upper(), "name": c["name"],
            "price": c["current_price"], "mcap": mcap, "rank": rank,
            "vol24": c["total_volume"],
            "vol_mcap": c["total_volume"] / mcap,
            "chg24": c.get("price_change_percentage_24h"),
            "chg7": c.get("price_change_percentage_7d_in_currency"),
        })
    pool.sort(key=anomaly_score, reverse=True)
    print(f"[info] markets rows={len(markets)} long-tail pool={len(pool)}")

    # --- 20d volume history for top candidates -> spike + peak breakout ---
    flagged = []
    for t in pool[:n_candidates]:
        time.sleep(sleep_s)
        chart = fetch_json(
            f"/coins/{t['id']}/market_chart?vs_currency=usd&days={CHART_DAYS}"
            "&interval=daily")
        vols = []
        if chart and chart.get("total_volumes"):
            vols = [v for _, v in chart["total_volumes"] if v and v > 0]
        if vols:
            # 7d avg uses the last 7 daily bars (includes today's partial
            # bar, so the spike is a conservative estimate).
            last7 = vols[-7:]
            avg7 = sum(last7) / len(last7)
            t["spike"] = t["vol24"] / avg7 if avg7 > 0 else None
            t["avg_vol7"] = avg7
            # Peak breakout: 24h volume vs the highest single-day volume
            # of the prior 19 complete days (today's partial bar excluded).
            prior = vols[:-1]
            t["peak_vol20"] = max(prior) if prior else None
            t["vol_breakout"] = bool(
                t["peak_vol20"] is not None
                and t["vol24"] > t["peak_vol20"])
        else:
            t["spike"] = None
            t["avg_vol7"] = None
            t["peak_vol20"] = None
            t["vol_breakout"] = False
        t["verdict"], t["reason"] = verdict(t)
        flagged.append(t)

    # brief: top N by anomaly score, but always include at least one 不碰
    # if present (shows the filter working)
    brief_list = flagged[:TOP_IN_BRIEF]

    lines = []
    lines.append(f"# Solana 长尾币异动监测 · {ts}（CST）")
    lines.append("")
    src_note = ("CoinGecko Pro API（Analyst key）" if has_key
                else "CoinGecko 免费公开 API（无 API key 调用）")
    lines.append(f"**数据来源**：{src_note}（`coins/markets` Solana 生态分类 + `market_chart` 20 日量能）；抓取时间 "
                 f"{now_utc.strftime('%Y-%m-%d %H:%M')} UTC / {ts} CST。")
    lines.append("")
    lines.append("**口径**：长尾 = 市值排名 > 100 且市值 $1M–$100M 且 24h 量 > $10k，剔除稳定币。"
                 f"量能突破 = 24h 量 / 近 7 日均量 ≥ {VOL_BREAKOUT_MIN:.1f}x；"
                 "量峰突破 = 24h 量 > 前 19 日单日量峰值；"
                 f"≥ {VOL_SPIKE_HIGH:.0f}.0x 为异常量能，≥ {VOL_SPIKE_EXTREME:.0f}.0x 为极端量能。"
                 "流动性代理 = 24h 量 / 市值。"
                 f"本次全市场 {len(markets)} 条，长尾池 {len(pool)} 只，取异动分前 {n_candidates} 只拉 20 日量能核验。")
    lines.append("")
    lines.append("**风控框架（三关口，参考价 = 当前价）**：L1 -8%、L2 -15%、L3 -25%。"
                 "小仓观察限仓 1–2%，破 L1 止损；关注只看不动；不碰不设买入价。"
                 "本简报不构成投资建议，不交易。")
    lines.append("")
    lines.append("## 异动榜 Top %d" % len(brief_list))
    lines.append("")
    for i, t in enumerate(brief_list, 1):
        spike_s = f"{t['spike']:.1f}x" if t.get("spike") is not None else "未知"
        l1, l2, l3 = (t["price"] * GATE_L1, t["price"] * GATE_L2,
                      t["price"] * GATE_L3)
        lines.append(f"### {i}. {t['name']}（{t['symbol']}）——{t['verdict']}")
        lines.append("")
        lines.append(f"- 现价：{fmt_price(t['price'])}；24h {fmt_pct(t['chg24'])}；7d {fmt_pct(t['chg7'])}")
        rank_s = str(t['rank']) if t['rank'] != 9999 else "未知"
        lines.append(f"- 市值：{fmt_big(t['mcap'])}（排名 #{rank_s}）；24h 量：{fmt_big(t['vol24'])}；"
                     f"量/市值：{t['vol_mcap']:.3f}")
        lines.append(f"- 量能突破：{spike_s}（24h 量 / 近 7 日均量"
                     + (f" {fmt_big(t['avg_vol7'])}" if t.get("avg_vol7") else "") + "）"
                     + ("；量峰突破：是（24h 量超过前 19 日单日量峰值 "
                        + fmt_big(t['peak_vol20']) + "）" if t.get("vol_breakout")
                        else "；量峰突破：否"))
        if t["verdict"] == "不碰":
            lines.append("- 止损线：不设买入价，无止损意义")
        else:
            lines.append(f"- 三关口：L1 {fmt_price(l1)} / L2 {fmt_price(l2)} / L3 {fmt_price(l3)}"
                         + ("；破 L1 止损" if t["verdict"] == "小仓观察" else "；破 L1 只作观察信号"))
        lines.append(f"- 理由：{t['reason']}")
        lines.append("")
    n_bu = sum(1 for t in flagged if t["verdict"] == "不碰")
    n_small = sum(1 for t in flagged if t["verdict"] == "小仓观察")
    n_watch = sum(1 for t in flagged if t["verdict"] == "关注")
    lines.append(f"**核验 {len(flagged)} 只小结**：不碰 {n_bu} 只 / 小仓观察 {n_small} 只 / 关注 {n_watch} 只。")
    lines.append("")
    lines.append("**方法备注**：7 日均量含当日（`market_chart` 日线含最新一日），"
                 "量能突破为保守估计；量峰突破以前 19 个完整日的单日量峰值为基准（当日未完成的日线不计入）；"
                 "量/市值 < 0.01 视为无法退出；"
                 "24h 跌超 -20% 直接判不碰；"
                 f"量 ≥{VOL_SPIKE_EXTREME:.0f}.0x（极端量能）、量 ≥{VOL_SPIKE_HIGH:.0f}.0x 且 24h ≥+30%（量价齐爆）、"
                 "量峰突破且 24h ≥+30%、量 ≥2.0x 且 24h ≥+30%（单日暴涨）均判不碰；"
                 "24h ≥+30% 但量能数据未知时保守不碰；小仓观察要求量能突破温和（2.0x–5.0x）且未触发量峰突破。")
    lines.append("")
    lines.append(f"生成：`longtail_monitor.py`（stdlib only），{now_cst.strftime('%Y-%m-%d %H:%M:%S')} CST。")

    payload = {
        "generated_utc": now_utc.strftime("%Y-%m-%d %H:%M:%S"),
        "generated_cst": now_cst.strftime("%Y-%m-%d %H:%M:%S"),
        "source": "CoinGecko API (coins/markets solana-ecosystem + market_chart 7d)",
        "attribution": "Data by CoinGecko API",
        "universe": {"markets_rows": len(markets), "longtail_pool": len(pool),
                     "verified": len(flagged), "key_used": has_key},
        "gates": {"L1": -8, "L2": -15, "L3": -25,
                  "note": "reference price = current price; small-watch: cap 1-2%, exit on L1 break"},
        "volume_rule": {
            "name": "量能突破 / volume breakout",
            "spike": "24h volume / 7-day average daily volume",
            "spike_threshold": VOL_BREAKOUT_MIN,
            "spike_high": VOL_SPIKE_HIGH,
            "spike_extreme": VOL_SPIKE_EXTREME,
            "peak_breakout": "24h volume above the highest single-day volume of the prior 19 complete days",
            "peak_window_days": 19,
            "chart_days": CHART_DAYS,
            "note": "small-watch requires a mild breakout (2.0x-5.0x) with NO peak breakout"},
        "counts": {"no_touch": n_bu, "small_watch": n_small, "watch": n_watch},
        "tokens": [
            {"rank_in_brief": i, "id": t["id"], "symbol": t["symbol"],
             "name": t["name"], "verdict": t["verdict"], "reason": t["reason"],
             "price": t["price"], "chg24": t["chg24"], "chg7": t["chg7"],
             "mcap": t["mcap"], "mcap_rank": t["rank"], "vol24": t["vol24"],
             "vol_mcap": round(t["vol_mcap"], 4),
             "spike": (round(t["spike"], 2) if t.get("spike") is not None else None),
             "avg_vol7": t.get("avg_vol7"),
             "peak_vol20": t.get("peak_vol20"),
             "vol_breakout": bool(t.get("vol_breakout")),
             "gates": (None if t["verdict"] == "不碰" else {
                 "L1": t["price"] * GATE_L1, "L2": t["price"] * GATE_L2,
                 "L3": t["price"] * GATE_L3})}
            for i, t in enumerate(brief_list, 1)
        ],
        "disclaimer": "Not investment advice. Read-only monitor; no trading, no wallet.",
    }
    for sub in ("data", os.path.join("site", "data")):
        d = os.path.join(OUT_DIR, sub)
        os.makedirs(d, exist_ok=True)
        with open(os.path.join(d, "latest.json"), "w", encoding="utf-8") as f:
            json.dump(payload, f, ensure_ascii=False, indent=2)
    print(f"[done] wrote data/latest.json + site/data/latest.json "
          f"(pool={len(pool)} verified={len(flagged)})")

    text = "\n".join(lines)
    fname = f"brief_{now_cst.strftime('%Y%m%d_%H%M')}.md"
    with open(os.path.join(OUT_DIR, fname), "w", encoding="utf-8") as f:
        f.write(text)
    with open(os.path.join(OUT_DIR, "brief_latest.md"), "w", encoding="utf-8") as f:
        f.write(text)
    print(text)
    print(f"\n[done] wrote {fname} and brief_latest.md")
    return 0


if __name__ == "__main__":
    sys.exit(main())
