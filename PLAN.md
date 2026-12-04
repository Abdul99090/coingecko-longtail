# PLAN — CoinGecko "Long Tail" Hackathon (Superteam Earn), Track: AI Agents

Status: GAS dari Muhammad, 4 Des 2026 07:07 WIB. Dokumen ini = build prep; semua fakta di bawah dibaca live 4 Des 2026 (±07:10 WIB).

## Fakta hackathon (terverifikasi live dari listing resmi)

- Listing: https://superteam.fun/earn/listing/long-tail-ai-agents-with-coingecko-data/
- Penyelenggara: CoinGecko × Superteam. Jendela build 1–15 Des 2026.
- **Submit tutup: 15 Des 2026 23:59 UTC = 16 Des 06:59 WIB.** Hasil: 22 Des 2026.
- Hadiah track AI Agents (tunai hanya 1–3): **1st $3.000 USDC** + API Lite 1 thn · **2nd $2.000 USDC** + API Lite 1 thn · **3rd $1.250 USDC** + API Lite 1 thn · 4th–5th cuma paket API Analyst 1 thn (bukan tunai). USDC dibayar Superteam lewat Earn.
- Syarat produk: produk jalan (bukan slide/mockup), CoinGecko API = inti produk, **wajib pakai Solana** (data onchain Solana / wallet / tx / program), repo GitHub publik, video demo ≤3 menit (YouTube/Loom/X, bisa dibuka publik), README berisi langkah setup + `.env.example` (tanpa key asli) + seksi "How CoinGecko API is used" + "How Solana is used" + 2–4 screenshot/GIF, atribusi data CoinGecko di setiap tampilan data.
- Proyek harus dibangun selama hackathon (fitur dari proyek lama boleh hanya bila fitur baru yang jelas terpisah sejak 1 Des dan dijelaskan di README).
- Satu proyek = satu track. **Key API bocor / hasil fabrikasi = gugur.**
- Kriteria juri track ini: usefulness, CoinGecko data benar-benar menggerakkan produk, eksekusi end-to-end (juri bisa jalanin dari README), integrasi Solana yang bermakna, desain + demo 3 menit yang jelas. Lensa track: agen jalan andal sendiri + jawaban grounded di data (setiap angka bisa ditelusur ke sumbernya).

## Registrasi akses API Analyst gratis — STATUS: FORM KETEMU, ISI = LANGKAH BROWSER

- Mekanisme resmi (dari listing): isi **form Tally** → key CoinGecko Analyst dikirim ke email. **Form: https://tally.so/r/4arjxO** — tutup **12 Des 2026 23:59 UTC = 13 Des 06:59 WIB**. Key: 500k calls, 500 RPM, REST + WebSocket (tanpa webhook), gratis s/d 31 Des 2026.
- Field form (dibaca live dari form-nya):
  1. Email address → `kemzie797b@gmail.com` (key dikirim ke sini)
  2. Name → `Muhammad Abdul Faiz`
  3. X handle / profile link (opsional) → `@KenzieRefa`
  4. **Link profil Superteam Earn (WAJIB)** → dipakai panitia buat mencocokkan registrasi API dengan partisipasi hackathon. ⚠️ URL persis profil Muhammad belum tercatat di prep ini — ambil dari akun Superteam Earn-nya (login → profile) pas ngisi form; JANGAN dikarang.
  5. GitHub profile URL (opsional) → `https://github.com/Abdul99090`
  6. Country of residence (WAJIB, buat eligibility) → `Indonesia`
  - Kemungkinan ada pertanyaan lanjutan di langkah form berikutnya (mis. pilihan track → jawab **AI Agents**) + tombol submit di akhir.
- **Eligibility negara: AMAN.** Daftar negara terlarang CoinGecko (support.coingecko.com, dibaca live 4 Des): Afghanistan, Belarus, Myanmar, Kuba, Iran, Rusia, Korea Utara, dll. — **Indonesia TIDAK ada di daftar.**
- Kenapa key ini penting: endpoint onchain CoinGecko (inti produk kita) **mengunci akses tanpa key** (lihat hasil cek di bawah). Tanpa key Analyst, agen cuma bisa pakai endpoint market publik yang rate-limit-nya kecil.
- Sesudah key diterima via email: simpan lewat jalur aman (Secure Vault), JANGAN commit ke repo, JANGAN tulis ke file biasa/chat. Di repo cukup `.env.example`.

## Konsep produk — Token Due-Diligence Agent di Solana

Persis ide contoh resmi #1 di listing ("Token due-diligence agent"), diselaraskan ke kekuatan kita (radar token + audit wallet ala jalur BSC, dipindah ke Solana):

- **Input:** ticker atau alamat mint token Solana.
- **Agen mengumpulkan (semua dari CoinGecko API + RPC Solana):** riwayat harga & pergerakan 24h/7d/30d, likuiditas pool DEX + kedalaman, konsentrasi holder (top holders), flag keamanan token (mint authority / freeze authority masih aktif atau sudah dicabut), supply & distribusi, token pembanding se-kategori.
- **Output:** memo due-diligence pendek + **skor risiko** per komponen (likuiditas, konsentrasi holder, authority, volatilitas, umur token) — setiap angka di memo menautkan ke data sumbernya (grounded, sesuai lensa juri).
- **Mode monitor:** watchlist token; agen cek berkala dan menulis brief perubahan material (harga gerak tajam, likuiditas menyusut, holder besar bergerak) — menunjukkan agen "bekerja sendiri" (research + monitoring + reporting; trading TIDAK wajib menurut FAQ listing).
- Format antar-muka: CLI + laporan Markdown/HTML sederhana dulu; bot/brief berkala sebagai pembeda. Prioritas: jalan end-to-end dari README.

## Arsitektur ringkas

- **Bahasa/stack:** Python 3 (konsisten dengan tooling kita) — skrip agen tunggal + modul data; tanpa server berat. (Alternatif Node/TS hanya bila perlu; keputusan kunci di milestone 5 Des.)
- **Lapisan data:**
  - CoinGecko REST (host pro-api bila pakai key Analyst; public host buat fallback market data) — market data, search, categories, onchain token info/pools/top holders.
  - Solana JSON-RPC publik (`https://api.mainnet-beta.solana.com`) — verifikasi silang on-chain: `getTokenSupply`, `getAccountInfo` (mint/freeze authority), `getTokenLargestAccounts` (holder teratas).
  - Cache lokal JSON per token + timestamp, supaya demo hemat kuota dan setiap angka punya jejak sumber (endpoint + waktu ambil).
- **Lapisan agen:** pipeline deterministik: resolve token → kumpulkan data → hitung skor per komponen (aturan transparan, bukan angka karangan) → susun memo (template + ringkasan) → simpan laporan. Mode monitor = loop terjadwal membandingkan snapshot baru vs lama, brief hanya bila perubahan melewati ambang.
- **Keamanan:** key hanya dari env var; tidak pernah masuk repo/log; `.env.example` tanpa nilai asli.

## Hasil cek kelayakan teknis (LIVE, 4 Des 2026 ±07:10 WIB)

| Cek | Hasil |
|---|---|
| CoinGecko `GET /api/v3/ping` (tanpa key) | ✅ 200 — `{"gecko_says":"(V3) To the Moon!"}` |
| CoinGecko `GET /api/v3/simple/price?ids=solana` (tanpa key) | ✅ 200 — SOL $68.90, 24h −2.34% |
| CoinGecko `GET /api/v3/coins/markets?ids=bonk` (tanpa key) | ✅ 200 — data market lengkap (harga, mcap, volume, ATH) |
| CoinGecko `GET /api/v3/search?query=bonk` (tanpa key) | ✅ 200 |
| CoinGecko onchain `GET /api/v3/onchain/networks/solana/tokens/<BONK mint>/info` (tanpa key) | ❌ **401** — "Requests without API key are not allowed for this endpoint" |
| CoinGecko onchain token_price Solana (tanpa key) | ❌ **401** — sama |
| Solana RPC publik `getHealth` | ✅ `ok` |
| Solana RPC publik `getTokenSupply` (BONK) | ✅ 200 — supply + decimals terbaca |
| Solana RPC publik `getTokenLargestAccounts` (BONK) | ⚠️ attempt pertama kena **429** (rate limit metode berat di RPC publik) — retry dijadwalkan; jalur utama konsentrasi holder = endpoint CoinGecko onchain `top_holders` (butuh key), RPC publik hanya verifikasi silang dan harus di-throttle/cache |

Kesimpulan kelayakan:
- Market data CoinGecko bisa dipakai dari hari pertama **tanpa key** (cukup buat skeleton + demo awal, rate-limit publik kecil → wajib cache).
- Data onchain Solana dari CoinGecko (token info, pools, top holders) **wajib key** → registrasi form Tally = jalur kritis; fallback parsial: RPC publik Solana (supply + authority terbaca gratis; holder berat kena rate-limit).
- Tidak ada biaya apa pun yang dibutuhkan buat build: RPC publik Solana gratis, CoinGecko publik gratis, key Analyst gratis dari form.

Endpoint CoinGecko yang direncanakan (dibuktikan pas build):
- Market: `/search`, `/coins/markets`, `/coins/{id}`, `/coins/{id}/market_chart`, `/coins/categories`, `/global`.
- Onchain (butuh key): `/onchain/networks/solana/tokens/{mint}/info`, `.../pools`, `.../top_holders`, `/onchain/simple/networks/solana/token_price/{mint}`, megafilter buat mode scout (opsional).
- Solana RPC: `getAccountInfo` (authority), `getTokenSupply`, `getTokenLargestAccounts` (throttled), `getSignaturesForAddress` (aktivitas terakhir, opsional).

## Milestone harian (4–15 Des 2026)

- **4 Des:** GAS ✅ · prep ini · **form Tally diisi (browser/HP Muhammad)** · repo GitHub publik dibuat + skeleton README.
- **5 Des:** Kunci stack (Python) · modul CoinGecko market data (tanpa key) jalan: resolve ticker/mint → snapshot JSON ter-cache. KEPUTUSAN KONSEP FINAL (due-diligence agent) dikunci.
- **6 Des:** Skor risiko v1: likuiditas + volatilitas + umur dari market data; memo Markdown pertama end-to-end buat 3 token contoh.
- **7 Des:** Integrasi Solana RPC: authority check (mint/freeze) + supply masuk skor. Uji di token bersih vs token berisiko.
- **8 Des:** ~~(Key Analyst diharapkan sudah masuk email)~~ **KEY SUDAH MASUK 4 Des 07:12 WIB** (email Brian/CoinGecko) — tersimpan di `.env` chmod 600 di folder proyek ini (nilai key tidak pernah ditulis di chat/memory/repo); tes endpoint onchain masih jalan — integrasi endpoint onchain: token info, pools, top holders → komponen konsentrasi holder + likuiditas pool riil.
- **9 Des:** Mode monitor: watchlist + snapshot berkala + brief perubahan material.
- **10 Des:** Pembanding se-kategori di memo; atribusi CoinGecko di semua output; poles skor (kalibrasi ambang pakai contoh token nyata).
- **11 Des:** Uji end-to-end dari README di lingkungan bersih (juri bisa jalanin); perbaiki yang macet.
- **12 Des:** **DEADLINE form API (23:59 UTC)** — pastikan registrasi sudah terkirim jauh sebelum ini · feature freeze kasar.
- **13 Des:** Rekam video demo ≤3 menit (alur: masukkan token → memo + skor keluar → monitor brief).
- **14 Des:** README final (setup, .env.example, seksi CoinGecko + Solana, screenshot/GIF) · build in public: post progres X tag @coingecko_api + @superteam.
- **15 Des:** Submit di Superteam Earn **sebelum 23:59 UTC (16 Des 06:59 WIB)** — target kirim 15 Des sore WIB, jangan mepet.
- 22 Des: hasil diumumkan.

## Yang harus dibuktikan selama build (proof list)

1. Key Analyst diterima di email & endpoint onchain CoinGecko lolos pakai key itu (info/pools/top_holders Solana) — tanpa key = 401 (sudah terbukti).
2. Setiap angka di memo bisa ditelusur ke respons API tersimpan (endpoint + timestamp di cache).
3. Authority check Solana RPC cocok dengan flag keamanan CoinGecko buat token uji yang sama.
4. Skor risiko membedakan minimal 3 profil nyata: token mapan (mis. BONK), token likuiditas tipis, token dengan mint authority masih aktif.
5. Mode monitor menghasilkan brief hanya saat perubahan material (bukan spam per cek).
6. Repo publik jalan dari README di mesin bersih tanpa key asli ter-commit (cek `git log` bersih dari key).
7. Video demo ≤3 menit, publik, menampilkan alur penuh + atribusi CoinGecko.

## Checklist submit Superteam Earn (dari "What to submit" listing)

- [ ] Link live app/demo (agen tanpa UI → link repo)
- [ ] Repo GitHub publik
- [ ] Video demo ≤3 menit (YouTube/Loom/X, publik)
- [ ] README: langkah setup · `.env.example` (tanpa key asli) · seksi "How CoinGecko API is used" · seksi "How Solana is used" · 2–4 screenshot/GIF
- [ ] Atribusi data CoinGecko di setiap tampilan data (ikut attribution guide CoinGecko)
- [ ] Field form submit: nama proyek, peran CoinGecko API, cara pakai Solana, nama tim di X (dari bacaan sekunder — verifikasi ulang di form submit pas hari-H)
- [ ] Tidak ada key asli di repo / video / screenshot
- [ ] Submit sebelum 15 Des 23:59 UTC

## Risiko & catatan

- **Jalur kritis = form Tally.** Tanpa key Analyst, komponen onchain produk setengah lumpuh (401). Isi form paling lambat 5–6 Des, jangan tunggu 12 Des.
- RPC publik Solana rate-limit metode berat (429 terbukti) → cache + throttle; jangan jadikan satu-satunya sumber holder.
- Rate-limit CoinGecko publik kecil → semua panggilan lewat cache berkas dengan TTL.
- Key Analyst mati 31 Des 2026 — demo/juri jalan sebelum itu; jangan bangun fitur yang bergantung pada key sesudah 31 Des.
- Hadiah paket API (Lite/Analyst 1 thn) bukan tunai dan tidak bisa diuangkan — target realistis tetap USDC 1–3.
