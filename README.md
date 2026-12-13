# Solana Token Due-Diligence Agent

An autonomous research agent that produces a **grounded due-diligence memo**
for any Solana token: live market data, DEX liquidity, holder concentration,
and on-chain mint/freeze authority checks — combined into a transparent,
rule-based risk score. Give it a mint address (or a ticker) and it does the
research, cross-checks two independent sources, and writes the report itself.

Built for the CoinGecko "Long Tail" hackathon (Superteam Earn), **AI Agents**
track. Every figure in a memo is traced to the API response it came from
(endpoint + fetch timestamp are printed in the memo's Sources section).

## Quick start

Requirements: Python 3.10+ (standard library only — nothing to install).

```bash
git clone <this-repo>
cd coingecko-longtail

# 1. Configure your CoinGecko API key (required for on-chain endpoints)
cp .env.example .env
# edit .env and set COINGECKO_API_KEY=<your key>

# 2. Run a due-diligence memo for a Solana token
python -m src.cli JUPyiwrYJFskUPiHa7hkeR8VUtAeFoSYbKedZNsDvCN   # by mint address
python -m src.cli bonk                                            # or by ticker/name
```

The memo is printed to stdout and saved under `reports/`. Sample memos are
in [`samples/`](samples/).

Without a key, the agent still produces a memo from public market data plus
Solana RPC checks, and clearly marks the CoinGecko on-chain sections as
unavailable.

### Monitor mode (watchlist)

The agent also works unattended. Each monitor run snapshots every watched
token and compares it with the previous snapshot; a brief is written to
`reports/` **only when something material changed** — price move ≥10%,
top-pool liquidity drain ≥20%, top-10 holder share jump ≥5pp, a mint/freeze
authority change, or a risk-score drop ≥10 points. Quiet runs write nothing,
so it is safe to schedule hourly:

```bash
cp watchlist.example.txt watchlist.txt   # one mint/ticker per line
python -m src.monitor --watchlist watchlist.txt
# cron example:  17 * * * *  cd /path/to/repo && python -m src.monitor --watchlist watchlist.txt
```

Offline tests for the alert rules: `python -m unittest discover -s tests -v`

## Screenshots

![Due-diligence memo for BONK](docs/screenshot-memo.png)

![Monitor brief for a two-token watchlist](docs/screenshot-monitor.png)

## What the agent checks

| Component | Question it answers | Primary source |
|---|---|---|
| Liquidity | Can you actually trade this token without huge slippage? | CoinGecko on-chain pools (top pool reserves + volume) |
| Holder concentration | Could a few wallets dump the market? | CoinGecko top holders, cross-checked with Solana RPC largest accounts |
| Authority | Can supply be inflated, or accounts frozen, by a key holder? | Solana RPC parsed mint account (mint/freeze authority) |
| Volatility | How violently does the price move? | CoinGecko markets (24h / 7d change, distance from ATH) |
| Maturity | Is this an established asset or a newborn? | CoinGecko market cap (age when known) |

Each component scores 0–100 (100 = lowest risk) with its inputs printed next
to it; the overall score is a published weighted mean
(`src/scoring.py`). The rules are deterministic — same inputs, same memo.

## How CoinGecko API is used

CoinGecko is the agent's primary data source, via the **Pro API**
(`https://pro-api.coingecko.com/api/v3`, header `x-cg-pro-api-key`), falling
back to the public API for market endpoints when no key is configured:

- **Search** — `GET /search` resolves a ticker/name to a CoinGecko coin id
  and its Solana mint address.
- **Market data** — `GET /coins/markets` (price, market cap, FDV, volume,
  24h/7d change, ATH distance) and `GET /coins/{id}` for platform details.
- **On-chain token data** — `GET /onchain/networks/solana/tokens/multi/{mint}`
  for price/supply/market-cap of the mint itself.
- **On-chain pools** — `GET /onchain/networks/solana/tokens/{mint}/pools`
  for DEX liquidity: the deepest pool's reserves and 24h volume drive the
  liquidity score.
- **On-chain top holders** — `GET /onchain/networks/solana/tokens/{mint}/top_holders`
  for the holder distribution (top-1 / top-10 share, holder count) that
  drives the concentration score.

All responses are cached locally (`.cache/`, TTL per endpoint) to respect
rate limits and the hackathon quota, and so every number stays traceable.

## How Solana is used

Solana is not a label on the memo — the agent verifies claims directly
against the blockchain via the public JSON-RPC
(`https://api.mainnet-beta.solana.com`):

- `getAccountInfo` (jsonParsed) on the mint account reads the **mint
  authority** and **freeze authority** — the two flags that decide whether
  supply can be inflated or holder accounts frozen. This is the sole source
  for the authority score.
- `getTokenSupply` independently confirms the token's total supply and
  decimals against CoinGecko's figures.
- `getTokenLargestAccounts` cross-checks holder concentration from raw
  on-chain state (throttled + long-cache, because the public RPC
  rate-limits this heavy method).

## Project layout

```
src/
  config.py     env/.env loading (key never printed or committed)
  cache.py      file cache with fetch timestamps (source traceability)
  http_util.py  stdlib HTTP client with rate limiting + 429 backoff
  coingecko.py  CoinGecko Pro/public client + response shaping
  solana_rpc.py Solana JSON-RPC client + largest-account summaries
  scoring.py    transparent rule-based risk scores
  memo.py       Markdown memo renderer (with CoinGecko attribution)
  cli.py        python -m src.cli <mint-or-ticker>
  monitor.py    python -m src.monitor --watchlist watchlist.txt
samples/        example memos (JUP, BONK)
tests/          offline unit tests (monitor alert rules)
```

## Roadmap

- Category peer comparison inside the memo.
- More cross-checks: recent mint activity via `getSignaturesForAddress`.

## Attribution

Data provided by [CoinGecko](https://www.coingecko.com). On-chain
verification data comes from the Solana blockchain via public JSON-RPC.
This tool produces automated research, not financial advice.
