# Demo video script (≤3:00) — CoinGecko Long Tail, AI Agents track

Record terminal full-screen, font large. Do NOT show `.env` or the API key.
Pre-warm the cache once before recording so calls return fast on camera.

| Time | On screen | Say |
|---|---|---|
| 0:00–0:20 | README title + screenshots | "This is a Solana token due-diligence agent. Give it a mint address or ticker, and it researches the token itself — live CoinGecko market and on-chain data, cross-checked directly against the Solana blockchain — then writes a grounded risk memo." |
| 0:20–1:10 | `python -m src.cli bonk`, memo scrolling | "One command. It resolves BONK via CoinGecko search, pulls price, market cap and volume from the markets endpoint, then DEX pool liquidity and top-holder concentration from CoinGecko's on-chain Solana endpoints. Top 10 holders control about 40% — that's in the score, with the source endpoint and fetch time printed at the bottom. Every number traces to an API response." |
| 1:10–1:45 | Authority section of memo | "CoinGecko isn't the only source. The agent reads the mint account straight from Solana RPC: mint authority and freeze authority, both revoked for BONK, plus total supply verified on-chain. If an authority were still live, the authority score drops — that's the rug-pull check." |
| 1:45–2:15 | Score breakdown table | "Five components — liquidity, holder concentration, authority, volatility, maturity — each scored by published, deterministic rules in `src/scoring.py`. Same inputs, same memo. No invented numbers." |
| 2:15–2:45 | `python -m src.monitor --watchlist watchlist.txt` | "It also runs unattended. Monitor mode snapshots a watchlist on a schedule and writes a brief only when something material changes: price shock, liquidity drain, concentration jump, authority change. Quiet days stay quiet." |
| 2:45–3:00 | README quick start | "Python standard library only, runs from the README in two commands. Data provided by CoinGecko; authority verified on Solana. Thanks for watching." |

Checklist before upload: public/unlisted-public link opens without login ·
≤3:00 · no API key visible in any frame · CoinGecko attribution spoken/shown.
