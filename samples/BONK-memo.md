# Due-Diligence Memo — Bonk (BONK)

- **Mint address (Solana):** `DezXAZ8z7PnrnRJjz3wXBoRgixCa6xjnB7YaB1pPB263`
- **CoinGecko coin id:** `bonk`
- **Generated:** 2026-12-04 00:57 UTC
- **Overall risk score:** **71.8 / 100 — MODERATE RISK** (100 = lowest risk; weighted mean of the components below)

## Market snapshot (CoinGecko)

- Price: **$0.00000207** (24h -1.71%, 7d -5.66%)
- Market cap: $182,305,347.00 (rank #159)
- Fully diluted valuation: $182,305,347.00
- 24h trading volume: $34,816,887.00
- Distance from all-time high: -96.44%
- Total supply (CoinGecko on-chain): 87,994,263,605,198.5781 BONK

## Liquidity (CoinGecko on-chain pools)

- Top pool: **Bonk / SOL** on orca
- Pool reserves: **$206,874.79**
- Pool 24h volume: $342,546.73
- Pools tracked for this token: 20

## Holder concentration

- CoinGecko top holders: top 10 control **40.6%** of supply; largest holder 10.4%

## Authority & supply (Solana RPC, verified on-chain)

- Mint authority: **REVOKED (null)**
- Freeze authority: **REVOKED (null)**
- Decimals: 5
- On-chain total supply: 87994263585992.40576

## Risk score breakdown

| Component | Score /100 | Basis |
|---|---|---|
| Liquidity | 57.9 | Top pool reserves $206,875. 24h volume $342,547. |
| Holder concentration | 52.8 | Top 10 holders control 40.6% of supply. Largest single holder 10.4%. |
| Authority (mint/freeze) | 100.0 | Mint and freeze authorities are both revoked (null) — supply is fixed and accounts cannot be frozen by an authority. |
| Volatility | 80.8 | Largest move: 24h -1.7%, 7d -5.7%. Price is -96% below its all-time high — -8. |
| Maturity (size/age) | 70.2 | Market cap $182,305,347. |

Scoring rules are deterministic and published in `src/scoring.py` — the same inputs always produce the same memo.

## Data gaps

- Solana RPC getTokenLargestAccounts unavailable this run (public RPC rate-limits this method): HTTP 429:  {"jsonrpc":"2.0","error":{"code": 429,"message":"Too many requests for a specific RPC call"}, "id": 3 } 


## Sources

- CoinGecko on-chain token: `/onchain/networks/solana/tokens/multi/DezXAZ8z7PnrnRJjz3wXBoRgixCa6xjnB7YaB1pPB263` — fetched 2026-12-04 00:57 UTC
- CoinGecko markets: `/coins/markets?ids=bonk` — fetched 2026-12-04 00:57 UTC
- CoinGecko on-chain pools: `/onchain/networks/solana/tokens/DezXAZ8z7PnrnRJjz3wXBoRgixCa6xjnB7YaB1pPB263/pools` — fetched 2026-12-04 00:57 UTC
- CoinGecko top holders: `/onchain/networks/solana/tokens/DezXAZ8z7PnrnRJjz3wXBoRgixCa6xjnB7YaB1pPB263/top_holders` — fetched 2026-12-04 00:57 UTC
- Solana RPC token supply: `getTokenSupply` — fetched 2026-12-04 00:57 UTC
- Solana RPC mint account: `getAccountInfo (jsonParsed)` — fetched 2026-12-04 00:57 UTC

---
Data provided by [CoinGecko](https://www.coingecko.com) (market & on-chain data). Authority and supply figures are verified independently against the Solana blockchain via public JSON-RPC. This memo is automated research, not financial advice.
