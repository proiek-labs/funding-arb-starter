# funding-arb-starter (`proiek-labs/funding-arb-starter`)

Open-source, **100% read-only** Python starter kit for monitoring cross-venue perpetual funding-rate arbitrage opportunities across **Hyperliquid**, **dYdX v4**, **MEXC Futures**, and **Jupiter Perpetuals** using **I4BC.QUANT** ([quant.i4bc.com](https://quant.i4bc.com)).

**Live 15m-delayed board:** [quant.i4bc.com](https://quant.i4bc.com) · **8h Top-3 Telegram digest:** [t.me/i4bc_quant](https://t.me/i4bc_quant)


> **Disclaimer**: I4BC.QUANT is operated by Proiek LLC (Wyoming, USA). This starter kit is strictly read-only market intelligence (zero custody, zero private keys, zero order submission). Provided AS-IS and does not constitute financial advice.

## Features

- Typed Python client (`ProiekQuantClient`) for `/v1/health`, `/v1/live`, `/v1/spreads`, and `/v1/history`.
- Built-in rate-limit header awareness (`X-RateLimit-Remaining`, `X-Proiek-Data-Delay-Minutes`) with automatic backoff on HTTP 429.
- CLI real-time spread scanner filtering by minimum Net Spread APR, L2 `$10k` / `$50k` executability, and max fee breakeven hours.

## Quickstart

```bash
git clone https://github.com/proiek-labs/funding-arb-starter.git
cd funding-arb-starter
python3 -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"

cp .env.example .env
# Add your Free (15m delayed) or Real-Time USDC API key from https://quant.i4bc.com

funding-arb-scan --min-net-apr 15 --size 10k
```

## Example Usage (Python)

```python
from funding_arb_starter.client import ProiekQuantClient

with ProiekQuantClient(api_key="pk_live_...") as client:
    spreads = client.get_spreads(executable_10k=True, min_net_apr=20.0, limit=5)
    for opp in spreads["data"]:
        print(
            f"{opp['symbol']} | LONG {opp['long_venue']} / SHORT {opp['short_venue']} "
            f"| Net APR: {opp['net_spread_apr']}%"
        )
```

## Get an API Key

- **Free Delayed (15m, 5 req/min)** or **Real-Time Plans (USDC on Base / Arbitrum / Solana)**: [quant.i4bc.com](https://quant.i4bc.com/#pricing) — no email required.
- **OpenAPI 3.1 Docs**: [quant.i4bc.com/docs](https://quant.i4bc.com/docs)
