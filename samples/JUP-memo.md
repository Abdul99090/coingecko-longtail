# Due-Diligence Memo — Jupiter (JUP)

- **Mint address (Solana):** `JUPyiwrYJFskUPiHa7hkeR8VUtAeFoSYbKedZNsDvCN`
- **CoinGecko coin id:** `jupiter-exchange-solana`
- **Generated:** 2026-12-04 00:57 UTC
- **Overall risk score:** **72.1 / 100 — MODERATE RISK** (100 = lowest risk; weighted mean of the components below)

## Market snapshot (CoinGecko)

- Price: **$0.239998** (24h +4.71%, 7d +0.48%)
- Market cap: $797,008,436.00 (rank #75)
- Fully diluted valuation: $1,647,500,317.00
- 24h trading volume: $68,573,255.00
- Distance from all-time high: -88.00%
- Total supply (CoinGecko on-chain): 6,861,485,400.0823 JUP

## Liquidity (CoinGecko on-chain pools)

- Top pool: **JUP / SOL** on meteora
- Pool reserves: **$1,636,439.45**
- Pool 24h volume: $2,411,077.80
- Pools tracked for this token: 20

## Holder concentration

- CoinGecko top holders: top 10 control **64.6%** of supply; largest holder 24.8%

## Authority & supply (Solana RPC, verified on-chain)

- Mint authority: **REVOKED (null)**
- Freeze authority: **REVOKED (null)**
- Decimals: 6
- On-chain total supply: 6861485400.082285

## Risk score breakdown

| Component | Score /100 | Basis |
|---|---|---|
| Liquidity | 80.3 | Top pool reserves $1,636,439. 24h volume $2,411,078. |
| Holder concentration | 27.4 | Top 10 holders control 64.6% of supply. Largest single holder 24.8%. |
| Authority (mint/freeze) | 100.0 | Mint and freeze authorities are both revoked (null) — supply is fixed and accounts cannot be frozen by an authority. |
| Volatility | 78.9 | Largest move: 24h +4.7%, 7d +0.5%. |
| Maturity (size/age) | 83.0 | Market cap $797,008,436. |

Scoring rules are deterministic and published in `src/scoring.py` — the same inputs always produce the same memo.

## Data gaps

- Solana RPC getTokenLargestAccounts unavailable this run (public RPC rate-limits this method): HTTP 429:  {"jsonrpc":"2.0","error":{"code": 429,"message":"Too many requests for a specific RPC call"}, "id": 1 } 


## Sources

- CoinGecko on-chain token: `/onchain/networks/solana/tokens/multi/JUPyiwrYJFskUPiHa7hkeR8VUtAeFoSYbKedZNsDvCN` — fetched 2026-12-04 00:55 UTC
- CoinGecko markets: `/coins/markets?ids=jupiter-exchange-solana` — fetched 2026-12-04 00:56 UTC
- CoinGecko on-chain pools: `/onchain/networks/solana/tokens/JUPyiwrYJFskUPiHa7hkeR8VUtAeFoSYbKedZNsDvCN/pools` — fetched 2026-12-04 00:55 UTC
- CoinGecko top holders: `/onchain/networks/solana/tokens/JUPyiwrYJFskUPiHa7hkeR8VUtAeFoSYbKedZNsDvCN/top_holders` — fetched 2026-12-04 00:55 UTC
- Solana RPC token supply: `getTokenSupply` — fetched 2026-12-04 00:55 UTC
- Solana RPC mint account: `getAccountInfo (jsonParsed)` — fetched 2026-12-04 00:55 UTC

---
Data provided by [CoinGecko](https://www.coingecko.com) (market & on-chain data). Authority and supply figures are verified independently against the Solana blockchain via public JSON-RPC. This memo is automated research, not financial advice.
