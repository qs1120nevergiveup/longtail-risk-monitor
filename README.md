# Long Tail Risk Monitor

**Solana 长尾币风控监测智能体** —— 确定性规则引擎，每天扫描 Solana 生态 250 只币，隔离约 130 只长尾币，对异动标的给风控结论（不碰 / 小仓观察限仓 1-2% / 关注）+ 三关口止损线 L1 -8% / L2 -15% / L3 -25%，没有止损线就不建议买入。只读数据，不交易，不碰钱包。

Live demo: https://longtail-risk-monitor.pages.dev

## 它做什么（与官方食谱的区别）

官方食谱 "24/7 market agent" 是浏览器 LLM 钱包问答：用户提问 + 钱包地址，模型调接口回答。无仓位、无止损、无系统性筛选。

本产品是主动全市场扫描 + 风控决策层：筛选 + 限仓 + 三关口止损，结论全部由规则算出、零编造。

短板要诚实写：结论全部由规则算出；LLM 解释层已上线网站（explain.py，Groq 免费模型），但只解释已核验的数字、不参与结论与止损决策，每句解释逐数核对通过后才展示；Solana 集成：Solana 生态分类市场数据 + 钱包视图（wallet.py，CoinGecko onchain 接口，需 Analyst key；网站钱包区展示一只真实新建钱包的只读 $0 持仓）。

## 快速开始

```bash
# 无 key 可跑（免费公开 API）
python3 longtail_monitor.py

# 有 Analyst key 时（核验前 24 只、速度更快）
COINGECKO_API_KEY=xxx python3 longtail_monitor.py
```

## 输出文件说明

- `brief_YYYYMMDD_HHMM.md`：带时间戳的研究简报
- `brief_latest.md`：最新简报（最近一次运行的完整副本）
- `data/latest.json`：网站用结构化数据
- `site/data/latest.json`：Cloudflare Pages 静态站数据源

## 长尾口径与风控框架

**长尾口径**：市值排名 > 100 且市值 $1M–$100M 且 24h 量 > $10k，剔除稳定币。

**量能突破（volume breakout，量化阈值）**：量能倍数 = 24h 量 / 近 7 日均量。
- ≥ **2.0x** → 量能突破触发，进入异动池
- ≥ **5.0x** → 异常量能（配合 24h ≥ +30% 判不碰）
- ≥ **8.0x** → 极端量能（直接判不碰）

**量峰突破（peak breakout）**：24h 量 > 前 19 日单日量峰值（`market_chart` 取 20 日窗口，最后一日为未完成日线、不计入峰值）。量峰突破且 24h ≥ +30% 判不碰；小仓观察要求量能突破温和（2.0x–5.0x）且**未触发**量峰突破。

**AI 解释层（已上线网站）**：每只被核验的币附一条 LLM 一句话解释（`llm_explanation` 字段，`explained_by: llm` + `verified: true`）。LLM 只解释、不决策：结论与三关口仍由规则算出；解释中每个数字都与已核验事实逐数比对，出现未验证数字即丢弃、回退规则理由，网站上只展示核对通过的解释并标注“AI 解释 · 逐数核对通过”。无 key 或调用失败时整站回退规则理由，不展示空的或损坏的解释。

**三关口止损线**：
- L1 = -8%
- L2 = -15%
- L3 = -25%

**小仓观察限仓**：1-2%，破 L1 止损。

**结论**：
- **不碰**：硬风险（流动性不足 / 下跌动能未止 / FOMO 顶部）
- **小仓观察**：温和异动，限仓 1-2%，破 L1 止损
- **关注**：异动信号偏弱，只看不动

## How CoinGecko API is used

| Endpoint | Purpose | Rate Limit |
|----------|---------|------------|
| `GET /coins/markets?vs_currency=usd&category=solana-ecosystem&order=market_cap_desc&per_page=250&page=1&price_change_percentage=24h,7d` | Pull full Solana ecosystem market list (250 tokens), extract price, market cap, volume, 24h/7d change | Free tier: 约 5-15 次/分钟 |
| `GET /coins/{id}/market_chart?days=20` | Fetch 20-day historical volume: 7-day average for the volume-breakout ratio + prior-19-day single-day peak for the peak breakout | Analyst key widens verification from top 8 to top 24 candidates |

**Key usage notes**:
- No key required for basic operation (free public API)
- Optional `COINGECKO_API_KEY` env var enables faster polling (0.25s vs 1.5s sleep) and wider verification scope
- Key is read ONLY from environment variable, never hardcoded or written to disk
- Attribution: All CoinGecko data displays "Data by CoinGecko API"

## How Solana is used

- **Solana ecosystem market data**: Uses CoinGecko's `solana-ecosystem` category to filter tokens native to the Solana blockchain
- **On-chain wallet view** (`wallet.py`, also live on the site): CoinGecko on-chain API endpoint `/onchain/wallets/{address}/balances?networks=solana` for wallet balance queries (requires Analyst key). Verified 2026-12-05 both ways: a fresh user wallet returns 200 with empty balances ($0.00, status `empty`), and a public labeled address (Binance cold wallet, Arkham guide) returns 200 with 50 holdings (~$1.47B). Note: the undocumented path `/onchain/networks/solana/addresses/{address}` 404s for every address and must not be used — a 404 means "no balance record", not "empty wallet".

## Honest Limitations

- 免费 API 每轮只核验前 8 只（有 Analyst key 时可核验前 24 只）
- 7 日均量含当日（非完整 7 天历史）；量峰突破以前 19 个完整日的单日量峰值为基准
- 量/市值不能识别刷量（无法区分真实成交与操纵）
- LLM 解释层只解释、不决策；逐数核对失败或无 key 时回退规则理由

## Built during the hackathon

全部写于 2026-12-03–12-05，赛期内新建。符合 Superteam x CoinGecko "Long Tail" 黑客松参赛资格（赛期 12-01–12-15）。

## Screenshots

实拍于 live demo（2026-12-05 23:43 CST，数据生成于 23:25:06 CST；结论分布 不碰 7 / 小仓观察 0 / 关注 17，异动榜 Top 5）：

![Dashboard](screenshots/dashboard.png)
*整站总览：标题 + 4 张统计卡（250 / 140 / 24 / 结论分布）+ 筛选器 + 异动榜 Top 5 首张代币卡*

![Token card](screenshots/token-card.png)
*BBSOL 卡片特写：关注徽章、价格与涨跌幅、三关口 L1/L2/L3、量能突破倍数、规则理由、AI 解释*

![Methodology](screenshots/methodology.png)
*方法口径区：长尾定义、量能突破、AI 解释、三关口止损、免责声明*

![Filter: no-touch](screenshots/filters.png)
*点选「不碰」筛选器后的视图（APE 卡片，不碰徽章）*

钱包视图（只读 $0 钱包）见 live demo 页面下方；截图脚本见 `tools/screenshot_site.py`（Playwright + Chromium，可复现）。

---

**归因**: Data by CoinGecko API

**免责声明**: 本工具仅供研究参考，不构成投资建议。程序只读数据，不执行任何交易操作。使用者应自行承担投资风险。
