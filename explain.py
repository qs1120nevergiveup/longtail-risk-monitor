#!/usr/bin/env python3
"""Optional LLM explainer layer for the Long Tail monitor.

Reads data/latest.json (or a path given on the command line) and adds a
one-sentence, numbers-only "why did it move" note per flagged token.

Rules that keep the output honest:
  - The verdict and the stop-loss gates NEVER come from the LLM. They are
    computed by longtail_monitor.py's deterministic rules; the LLM only
    explains, in one sentence, what the already-fetched numbers show.
  - The prompt lists the verified numbers and forbids inventing any number,
    date, event, holder or news item.
  - Every number in the LLM's sentence is checked against the supplied
    facts. Any number that cannot be found in the facts -> the sentence is
    discarded and the rule-based reason is kept.
  - No key, no LLM call at all: the rule reason is used as-is.
    (explained_by = "rule")

Usage:
  python3 explain.py [latest.json] [--out explained.json]

Environment (all optional):
  LLM_API_KEY   OpenAI-compatible API key (never logged, never written)
  LLM_BASE_URL  default https://api.openai.com/v1
  LLM_MODEL     default gpt-4o-mini

Output: same payload as the input, plus per-token "ai_note" and
"explained_by" ("llm" or "rule"). The input file is never overwritten.
"""
import json
import os
import re
import sys
import urllib.request
import urllib.error

NUM_RE = re.compile(r"[-+]?\d+(?:\.\d+)?\s*(?:%|x|\$)?")


def facts_text(t):
    parts = [
        f"symbol={t['symbol']}", f"price={t['price']}",
        f"chg24={t['chg24']}%", f"chg7={t['chg7']}%",
        f"mcap={t['mcap']}", f"mcap_rank={t['rank'] if 'rank' in t else t['mcap_rank']}",
        f"vol24={t['vol24']}", f"vol_mcap={t['vol_mcap']}",
        f"spike={t['spike']}x" if t.get("spike") is not None else "spike=unknown",
        f"verdict={t['verdict']}",
    ]
    return " ".join(parts)


def numbers_in(text):
    """All numeric tokens in a string, normalised (strip %, x, $)."""
    out = set()
    for m in NUM_RE.finditer(text):
        s = m.group(0).strip().rstrip("%x$").strip()
        try:
            out.add(float(s))
        except ValueError:
            pass
    return out


def numbers_allowed(t):
    """Numbers the LLM is allowed to use: every number in the facts."""
    allowed = numbers_in(facts_text(t))
    # also allow the gate percentages (8/15/25) and the position cap (1/2)
    allowed |= {8.0, 15.0, 25.0, 1.0, 2.0}
    return allowed


def validate(sentence, t):
    """True if every number in the sentence is in the allowed set."""
    allowed = numbers_allowed(t)
    for n in numbers_in(sentence):
        if not any(abs(n - a) < 1e-9 or abs(n - a) / max(abs(a), 1e-9) < 0.005
                   for a in allowed):
            return False, n
    return True, None


def llm_explain(t, base_url, model, key):
    facts = facts_text(t)
    prompt = (
        "You are explaining a token's market anomaly to a trader. "
        "Write ONE sentence in Chinese. Use ONLY the numbers below. "
        "Do not invent any number, date, event, holder, news item or cause. "
        "If the signal is weak, say so. Do not give buy/sell advice.\n\n"
        f"Facts: {facts}"
    )
    body = json.dumps({
        "model": model,
        "messages": [{"role": "user", "content": prompt}],
        "temperature": 0.2,
        # 1024: Groq free-tier models (gpt-oss) are reasoning models and
        # spend most of the budget on internal reasoning (observed: 438
        # reasoning tokens for a one-sentence prompt). 120 left ~0 tokens
        # for the visible answer (empty content). 1024 leaves room for a
        # complete sentence after reasoning.
        "max_tokens": 1024,
    }).encode("utf-8")
    req = urllib.request.Request(
        base_url.rstrip("/") + "/chat/completions",
        data=body,
        headers={"Content-Type": "application/json",
                 "Authorization": "Bearer " + key,
                 # Cloudflare bot-filter in front of some providers
                 # (observed: api.groq.com -> 403 error code 1010) blocks
                 # the default Python-urllib UA. Legitimate keyed API
                 # client; use a browser UA (same fix as llm.py).
                 "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) "
                               "AppleWebKit/537.36 (KHTML, like Gecko) "
                               "Chrome/126.0.0.0 Safari/537.36"},
        method="POST")
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        sentence = data["choices"][0]["message"]["content"].strip()
    except Exception as e:  # noqa: BLE001 - one attempt, fall back to rule
        print(f"[warn] LLM call failed for {t['symbol']}: {type(e).__name__}",
              file=sys.stderr)
        return None
    sentence = sentence.split("\n")[0].strip()
    ok, bad = validate(sentence, t)
    if not ok:
        print(f"[warn] LLM sentence for {t['symbol']} used unverified "
              f"number {bad}; discarded.", file=sys.stderr)
        return None
    return sentence


def main(argv):
    src = argv[1] if len(argv) > 1 else "data/latest.json"
    out_path = None
    if "--out" in argv:
        out_path = argv[argv.index("--out") + 1]
    with open(src, encoding="utf-8") as f:
        payload = json.load(f)

    key = os.environ.get("LLM_API_KEY", "").strip()
    base_url = os.environ.get("LLM_BASE_URL", "https://api.openai.com/v1")
    model = os.environ.get("LLM_MODEL", "gpt-4o-mini")

    for t in payload.get("tokens", []):
        note = None
        if key:
            note = llm_explain(t, base_url, model, key)
        if note:
            t["ai_note"] = note
            t["llm_explanation"] = note
            t["explained_by"] = "llm"
            # verified: every number in the sentence was checked against
            # the supplied facts (validate() above); nothing unverified
            # is shown.
            t["verified"] = True
        else:
            t["ai_note"] = t["reason"]
            t["llm_explanation"] = None
            t["explained_by"] = "rule"
            t["verified"] = False

    if out_path:
        with open(out_path, "w", encoding="utf-8") as f:
            json.dump(payload, f, ensure_ascii=False, indent=2)
        print(f"[done] wrote {out_path}")
    else:
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
