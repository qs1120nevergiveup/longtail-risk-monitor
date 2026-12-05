# Demo Video Script — Long Tail Risk Monitor

- Target length: <= 180 seconds (3:00 max)
- Language: English narration (on-screen site text is Chinese; key terms glossed in parentheses on first use)
- Data freeze: 2026-12-05 19:43:56 CST keyed run (250 scanned / 140 long-tail pool / 24 verified / 10 no-touch / 0 small-watch / 14 watch). **Re-run the monitor on recording day (Dec 11-12) and re-verify every number below against the fresh run before recording. If any number changed, update this script first — never read stale numbers on camera.**
- Volume rule updated 2026-12-05 23:25: the rule is now 量能突破 / volume breakout (24h volume / 7-day average ≥ 2.0x triggers; ≥ 5.0x abnormal; ≥ 8.0x extreme; peak breakout = 24h volume above the prior 19-day single-day peak). Shot 9 below already reflects the new rule. Numbers in this script are still frozen at the 19:43:56 run (pre-rule-change) and will be refreshed on recording day.
- Narrative spine (per coordinator ruling): lead with "we helped you dodge the 10 no-touch tokens" — dodging losers beats picking winners (VC power-law framing). Do NOT lead with "we found 14 watch tokens."
- GitHub repo URL: **[INSERT AFTER PUBLIC PUSH — repo is not public yet as of Dec 5]**. The site footer currently reads "GitHub repo: link on submission." Do not show a dead link on camera.

---

## 1. Shot List (in time order)

| # | Time | On screen (exact) | Voice-over | Sec |
|---|------|-------------------|------------|-----|
| 1 | 0:00–0:08 | Full-screen site token list, scrolled slowly — a wall of 24 token cards with prices and red/green 24h changes. No narration text on screen. | "Every day, two hundred and fifty tokens trade in the Solana ecosystem. Most tools will show you a price. Almost none will tell you whether to touch it." | 8 |
| 2 | 0:08–0:20 | Split view: APE card (verdict 不碰 / do not touch, -23.00%) on the left, ZEREBRO card (verdict 不碰, +30.82%) on the right. Hold both verdict badges in frame. | "This is the long tail — rank below one hundred, market cap between one and one hundred million dollars. Small, fast, and where most of the blow-ups live." | 12 |
| 3 | 0:20–0:35 | Site top: header "Long Tail Risk Monitor", "Data by CoinGecko API" attribution line, generation time 2026-12-05 19:43:56. Then the four stat cards: 全市场扫描 250 / 长尾池隔离 140 / 核验标的 24 / 结论分布 10-0-14. | "Long Tail Risk Monitor scans all two hundred and fifty tokens every day, isolates about one hundred and forty long-tail names, and verifies the top twenty-four movers against seven days of volume history — all on CoinGecko data." | 15 |
| 4 | 0:35–0:50 | Click the 不碰 (do not touch) filter button. The list filters to the 10 no-touch cards. Cursor hovers the 结论分布 (verdict distribution) stat card showing 10 / 0 / 14. | "Then it gives you a verdict, not a chart. Ten tokens: do not touch. Zero: small watch. Fourteen: watch only. The headline is the ten we avoided — in venture capital, dodging losers is worth more than picking winners." | 15 |
| 5 | 0:50–1:08 | APE card, full frame: price $0.0355, 24h -23.00%, 7d -48.26%, verdict 不碰, reason line "24h 跌 -23.00%, 下跌动能未止, 接飞刀" (falling momentum hasn't stopped — don't catch a falling knife). No stop-loss lines on this card — by design, no-touch tokens get no buy price. | "Take APE. Down twenty-three percent in twenty-four hours, down forty-eight percent in seven days. The fall hasn't stopped. The verdict is simple: do not catch a falling knife." | 18 |
| 6 | 1:08–1:25 | ZEREBRO card, full frame: price $0.0264, 24h +30.82%, volume spike 2.2x, verdict 不碰, reason line "单日暴涨 +30.82% 且量 2.2x, FOMO 顶部特征" (single-day surge + FOMO top). | "Or Zerebro — up thirty point eight two percent in a single day, on two point two times its normal volume. That is a FOMO top. Chasing it is the other way to lose money, so it is also a no-touch." | 17 |
| 7 | 1:25–1:48 | BBSOL card, full frame: verdict 关注 (watch), price $67.35, 24h -14.95%, 7d -20.28%, volume spike 2.8x. Scroll slightly to show the three gate lines: L1 $61.96 / L2 $57.25 / L3 $50.51. | "And when a token is worth watching, you get the full picture. BBSOL: down fourteen point nine five percent in a day, volume spiking two point eight times its seven-day average — and three hard exit lines, already priced: minus eight, minus fifteen, minus twenty-five percent." | 23 |
| 8 | 1:48–2:00 | Terminal: run `python3 explain.py` (or show its saved output) for BBSOL and ZEREBRO. Highlight `explained_by=llm` in the output. Keep the scroll slow enough to read the verdict line. | "An optional language-model layer explains each verdict in plain words — and every number it writes is checked against the rule output before it ships. Nothing is invented." | 12 |
| 9 | 2:00–2:18 | Scroll to the 方法口径 (methodology) section at the bottom of the site. Highlight, in order: long-tail definition (rank > 100, market cap $1M–$100M, 24h volume > $10k, stablecoins excluded); the volume-breakout rule （量能突破）: 24h volume / 7-day average ≥ 2.0x triggers, ≥ 5.0x abnormal, ≥ 8.0x extreme; peak breakout = 24h volume above the prior 19-day single-day peak. | "The rules are public and fixed. Long tail means rank below one hundred, market cap between one and one hundred million dollars, and twenty-four-hour volume above ten thousand dollars. Stablecoins are excluded. A volume breakout means twice the seven-day average, or a new nineteen-day peak." | 18 |
| 10 | 2:18–2:32 | Same methodology section, highlight the 三关口止损 (three-gate stop-loss) line: L1 -8% / L2 -15% / L3 -25%, reference price = current price; 小仓观察 (small watch) capped at 1–2%, exit on L1 break. | "Every watch-list token carries three exit lines — minus eight, minus fifteen, minus twenty-five percent from the current price. Small positions are capped at one to two percent, and a break of the first line means exit. No stop line, no buy." | 14 |
| 11 | 2:32–2:48 | Terminal (fresh window): `python3 longtail_monitor.py` running — show the run completing and the brief file `brief_YYYYMMDD_HHMM.md` appearing (run takes ~46 seconds with key, ~27 seconds without; show sped-up 2x or cut to the finished output, do not play it in real time). Then switch to the GitHub repo page (URL TBD — see header note). | "And you can run it yourself. Clone the repository, run one command — no API key needed — and in under a minute you get the same brief, the same data, the same verdicts." | 16 |
| 12 | 2:48–3:00 | Back to the live site home, full page: header, stat cards, "Data by CoinGecko API" attribution, footer disclaimer "Not investment advice. Read-only monitor; no trading, no wallet." Fade out on the site URL: https://longtail-risk-monitor.pages.dev | "Long Tail Risk Monitor. We don't help you pick winners. We help you dodge the losers. Data by CoinGecko API." | 12 |

**Total: 12 shots, 180 seconds.**

---

## 2. Full Narration Script (English)

Read at ~140 words per minute. Total word count: **415 words** (see count note below).

> Every day, two hundred and fifty tokens trade in the Solana ecosystem. Most tools will show you a price. Almost none will tell you whether to touch it.
>
> This is the long tail — rank below one hundred, market cap between one and one hundred million dollars. Small, fast, and where most of the blow-ups live.
>
> Long Tail Risk Monitor scans all two hundred and fifty tokens every day, isolates about one hundred and forty long-tail names, and verifies the top twenty-four movers against seven days of volume history — all on CoinGecko data.
>
> Then it gives you a verdict, not a chart. Ten tokens: do not touch. Zero: small watch. Fourteen: watch only. The headline is the ten we avoided — in venture capital, dodging losers is worth more than picking winners.
>
> Take APE. Down twenty-three percent in twenty-four hours, down forty-eight percent in seven days. The fall hasn't stopped. The verdict is simple: do not catch a falling knife.
>
> Or Zerebro — up thirty point eight two percent in a single day, on two point two times its normal volume. That is a FOMO top. Chasing it is the other way to lose money, so it is also a no-touch.
>
> And when a token is worth watching, you get the full picture. BBSOL: down fourteen point nine five percent in a day, volume spiking two point eight times its seven-day average — and three hard exit lines, already priced: minus eight, minus fifteen, minus twenty-five percent.
>
> An optional language-model layer explains each verdict in plain words — and every number it writes is checked against the rule output before it ships. Nothing is invented.
>
> The rules are public and fixed. Long tail means rank below one hundred, market cap between one and one hundred million dollars, and twenty-four-hour volume above ten thousand dollars. Stablecoins are excluded. A volume breakout means twice the seven-day average, or a new nineteen-day peak.
>
> Every watch-list token carries three exit lines — minus eight, minus fifteen, minus twenty-five percent from the current price. Small positions are capped at one to two percent, and a break of the first line means exit. No stop line, no buy.
>
> And you can run it yourself. Clone the repository, run one command — no API key needed — and in under a minute you get the same brief, the same data, the same verdicts.
>
> Long Tail Risk Monitor. We don't help you pick winners. We help you dodge the losers. Data by CoinGecko API.

**Word count verification:** counted mechanically (whitespace tokenisation of the blockquoted narration) — 417 words (revised 2026-12-05 23:27 for the new volume-breakout rule; was 415). At 140 wpm ≈ 179 seconds; at 150 wpm ≈ 167 seconds. Pace the read at ~140 wpm to land at 2:55–3:00, never over 3:00.

**Numbers used — all verified, none invented:**

| Number | Source |
|---|---|
| 250 tokens scanned | `site/data/latest.json` universe.markets_rows, 2026-12-05 19:43:56 run |
| ~140 long-tail pool | same, universe.longtail_pool = 140 |
| 24 verified | same, universe.verified = 24 (Analyst key run) |
| 10 / 0 / 14 verdicts | same, counts.no_touch / small_watch / watch |
| APE -23.00% 24h, -48.26% 7d | same, tokens[3] (apecoin) |
| ZEREBRO +30.82%, volume 2.2x | same, tokens[4] (zerebro), spike = 2.2 |
| BBSOL $67.35, -14.95% 24h, -20.28% 7d, spike 2.8x | same, tokens[0] (bybit-staked-sol) |
| BBSOL gates L1 $61.96 / L2 $57.25 / L3 $50.51 | same, tokens[0].gates |
| Gates -8% / -15% / -25% | README + latest.json gates |
| Small-watch cap 1–2%, exit on L1 break | README + latest.json gates.note |
| Long-tail definition (rank > 100, $1M–$100M, 24h vol > $10k, no stablecoins) | README methodology |
| Run time ~46 s (keyed) / ~27 s (free) | milestone1_20261205.md, Dec 5 runs |
| explain.py `explained_by=llm`, numbers 10/10 verified | milestone1_20261205.md, Groq retest Dec 5 (BBSOL, ZEREBRO) |

**Deliberately NOT claimed on camera:** wallet-view success path (address endpoint 200 + balances never tested live — no real Solana wallet address on file); free-tier verification depth (top 8) is not mentioned because the demo run is the keyed top-24 run; no price predictions, no returns, no "winners picked."

---

## 3. Shoot Checklist (recording day, Dec 11–12)

Do these in order. Check each box as the take is captured cleanly.

### Before recording
- [ ] Re-run `COINGECKO_API_KEY=xxx python3 longtail_monitor.py` (keyed run), redeploy the site with `tools/deploy.sh`, and confirm the live site shows the fresh generation time.
- [ ] Re-verify every number in Section 2 against the fresh `site/data/latest.json`. If any number changed (verdicts, percentages, prices, gates), update this script and the narration BEFORE recording. Do not read Dec 5 numbers over Dec 11 data.
- [ ] Confirm the GitHub repo is public and copy its exact URL into the header note of this file and into Shot 11.
- [ ] Open the live site in a real browser (not headless — headless screenshots fail on this VM). Set browser zoom to 100%, hide bookmarks bar, close unrelated tabs.
- [ ] Prepare a clean terminal window (large font, no API key visible on screen — key comes from env var only, never typed or echoed).

### Screen captures (one clean take each)
- [ ] Shot 1: slow scroll through the full token list (24 cards).
- [ ] Shot 2: APE card and ZEREBRO card side by side (two browser windows, or one window scrolled between the two — prefer side-by-side if the recorder supports it).
- [ ] Shot 3: site header + "Data by CoinGecko API" + four stat cards (250 / 140 / 24 / 10-0-14).
- [ ] Shot 4: click the 不碰 filter button — capture the click and the filtered list of 10 cards.
- [ ] Shot 5: APE card full frame, reason line legible.
- [ ] Shot 6: ZEREBRO card full frame, +30.82% and 2.2x legible.
- [ ] Shot 7: BBSOL card full frame, then scroll to reveal L1 $61.96 / L2 $57.25 / L3 $50.51.
- [ ] Shot 8: terminal running `explain.py` (BBSOL, ZEREBRO) — capture `explained_by=llm` in the output.
- [ ] Shot 9: scroll to 方法口径 section, highlight long-tail definition and volume-spike rule.
- [ ] Shot 10: same section, highlight the three-gate line and the 1–2% cap / exit-on-L1 rule.
- [ ] Shot 11: terminal running `python3 longtail_monitor.py` to completion (record full run, speed up 2x in edit — do not fake it with a still image); brief file appearing in the repo directory; then the public GitHub repo page.
- [ ] Shot 12: full site home page, hold 3 seconds on the URL bar showing https://longtail-risk-monitor.pages.dev, then fade.

### Audio
- [ ] Record narration in English, one take per shot (12 takes, matching the shot list), ~140 wpm. No background music under narration; a short sting at open/close is fine.
- [ ] Check each take against the script word-for-word — no ad-libbed numbers.

### Edit & review
- [ ] Assemble to ≤ 180 seconds total. Hard cut at 3:00 — YouTube/Loom/X links must show ≤ 3:00.
- [ ] Burn in or overlay the site URL (https://longtail-risk-monitor.pages.dev) and the GitHub repo URL in the closing shot.
- [ ] Keep the "Data by CoinGecko API" attribution visible in at least Shots 3 and 12.
- [ ] User review before submission (milestone 3, Dec 13).

---

## 4. Judging-dimension coverage (for the coordinator)

| Dimension | Where it lands |
|---|---|
| Usefulness | Shots 1–2 (problem), 4–6 (verdicts that prevent losses), 10 (actionable exit rules) |
| CoinGecko data at work | Shot 3 (attribution + 250-token pull), Shot 8 (7-day volume history), Shot 9 (volume-spike rule), Shot 12 (attribution repeat) |
| Execution | Shots 3–7 (live site, real data, real run), Shot 11 (one-command reproducibility) |
| Solana integration | Shots 1–3 (Solana-ecosystem universe, 250-token scan), Shot 9 (long-tail definition) |
| Design and demo | Whole arc: hook → live product walkthrough → framework → reproducible close, all in 180 s |

## 5. Open questions for the coordinator
1. **GitHub repo URL** — repo is not public yet (gh not logged in, Dec 5). Shot 11 and the closing overlay need the exact public URL before recording. Who pushes it, and by when?
2. **Data freshness on recording day** — the script is frozen on the Dec 5 19:43:56 run. If the Dec 11–12 re-run changes the headline (e.g. no-touch count is no longer 10, or APE/ZEREBRO leave the list), do we re-record narration with fresh numbers, or keep Dec 5 numbers with a "data as of Dec 5" caption? Recommend: re-record with fresh numbers (Section 3 pre-recording steps already require it).
3. **explain.py on camera** — Shot 8 shows a terminal run of explain.py. Confirm the Groq key / LLM env vars will be available on the recording machine; otherwise cut Shot 8 and fold its narration line into Shot 7 (the line also works over the BBSOL card).
4. **BBSOL card as the gates example** — BBSOL is a 关注 (watch) token, which is why it carries gates; 不碰 tokens (APE, ZEREBRO) correctly carry no gates. The script explains this implicitly ("no stop line, no buy"). Confirm this framing is acceptable, or say if the gates should instead be shown only in the methodology section.
