<p align="center"><img src="docs/images/logo.svg" width="112" height="112" alt="Aktuari MCP"></p>

<h1 align="center">Aktuari MCP</h1>

<p align="center"><img src="https://img.shields.io/badge/licence-MIT-12261F" alt="Licence: MIT"> <img src="https://img.shields.io/badge/python-3.10%2B%20stdlib%20only-12261F" alt="Python 3.10+, standard library only"> <img src="https://img.shields.io/badge/MCP-stdio-E8A23A" alt="MCP over stdio"> <a href="https://github.com/aimanmalib/aktuari-mcp/actions/workflows/ci.yml"><img src="https://github.com/aimanmalib/aktuari-mcp/actions/workflows/ci.yml/badge.svg" alt="CI: ujian"></a></p>

<p align="center"><b>Give an agent CoinMarketCap's ranking history as numbers.</b> · <i>Sejarah ranking CoinMarketCap untuk ejen, dalam angka.</i><br>
<a href="https://youtu.be/C0UmMauXmh4">▶ video demo, 92 s</a> · <a href="#cuba-dalam-60-saat">Cuba</a> · <a href="docs/EVAL.md">Eval</a> · <a href="https://aktuari.sasateguh.com">Laman langsung</a> · <a href="README.md">English</a><br>
Built in Malaysia by <a href="https://aimanmalib.com">Aiman Malib</a> · <a href="https://sasateguh.com">Sasa Teguh</a></p>

Dengan pelayan ini, ejen menjawab betul 20 daripada 20 soalan berangka; tanpanya, 3 daripada 20.

<p align="center"><img src="docs/images/symbols-odds.gif" width="49%" alt="find_asset dan asset_odds atas laman hidup"> <img src="docs/images/cohorts.gif" width="49%" alt="cohort_table: per 1,000 aset setiap tahun masuk yang masih dalam ranking selepas 12, 24, 36, 60 bulan"></p>

**Pelayan MCP yang memberi ejen sejarah ranking CoinMarketCap dalam bentuk angka: berapa lama aset seperti ini biasanya kekal
dalam ranking, yang mana satu antara 63 token `TRUMP` yang sebenar, dan semakan hidup CoinMarketCap dengan resit.**

Python 3.10+ biasa, pustaka standard sahaja, tiada langkah pemasangan. Ia bercakap MCP melalui stdio dan membaca fail terbitan awam
[Aktuari](https://aktuari.sasateguh.com) (jadual hayat yang dibina daripada setiap ranking bulanan CoinMarketCap
`listings/historical` sejak Mei 2013), serta satu panggilan hidup ke `/v2/cryptocurrency/info` CoinMarketCap.

Entri untuk **Build with CMC: API Hackathon Round 2** (#BuildwithCMC).

## Untuk juri: item wajib

| Item wajib | Di mana |
|---|---|
| Repo awam | https://github.com/aimanmalib/aktuari-mcp |
| Video demo | [▶ https://youtu.be/C0UmMauXmh4](https://youtu.be/C0UmMauXmh4) (92 s, bersuara, Inggeris; versi pertama: [81 s](https://youtu.be/bn5usMZzWgo)) |
| Pos di X | https://x.com/aimanmalib_/status/2130575198323974452 |
| Entri DoraHacks | https://dorahacks.io/buidl/53813 |
| Endpoint / laman langsung | https://aktuari.sasateguh.com (fail terbitan yang dibaca pelayan ini) dan `/v2/cryptocurrency/info` CoinMarketCap melalui `live_check` |
| Bukti panggilan sebenar | [`docs/receipts/`](docs/receipts/) (resit `live_check` hidup) dan [`eval/summary.json`](eval/summary.json) (40 larian ejen, setiap satu fail dalam [`eval/runs/`](eval/runs/)) |
| Nota tentang API | [Di mana API menghalang](#di-mana-api-menghalang) |

## Hasil: 10 soalan yang sama, dengan dan tanpa pelayan

Daripada [`eval/summary.json`](eval/summary.json) (snapshot kunci jawapan 2026-12-08 19:00 UTC, model `claude-haiku-5-5` dan
`claude-sonnet-5-5`, 40 larian, 0 gagal disiapkan):

| | Jawapan betul |
|---|---|
| Ejen **dengan** Aktuari MCP | **20 daripada 20** |
| Ejen yang sama, **tanpa** pelayan (tiada alat) | **3 daripada 20** |

Tanpa pelayan, ejen tahu id `TRUMP` rasmi, token yang terkenal, tetapi tersasar hampir setiap soalan yang memerlukan sejarah
ranking: kiraan simbol (teka 8 lawan 63), kadar kekal per 1,000 aset, kongsi tidak aktif (teka 28 % lawan 10.61 %). Dengan pelayan,
setiap larian memanggil alat sebelum menjawab. Soalan, kaedah, jadual setiap soalan dan had: [docs/EVAL.md](docs/EVAL.md) (Inggeris).
Setiap larian, termasuk kawalan, ialah satu fail dalam [`eval/runs/`](eval/runs/).

## Cuba dalam 60 saat

```sh
git clone https://github.com/aimanmalib/aktuari-mcp
cd aktuari-mcp
python3 -m unittest discover -s tests -t .     # luar talian, guna fixture yang dirakam
python3 examples/ask.py find_asset '{"query": "TRUMP", "limit": 3}'
```

`examples/ask.py` ialah klien MCP kecil: ia memulakan pelayan, membuat jabat tangan `initialize` dan mencetak satu hasil alat.

**Dari terminal** dengan baris arahan `claude`, dalam folder yang diklon:

```sh
claude mcp add aktuari -e PYTHONPATH="$PWD" -e CMC_API_KEY="$CMC_API_KEY" -- python3 -m aktuari_mcp
```

**Aplikasi desktop, editor dan klien MCP lain:** salin [`examples/mcp.json`](examples/mcp.json) ke tetapan MCP klien dan gantikan
`/path/to/aktuari-mcp` dengan folder yang diklon. Isi `CMC_API_KEY` hanya untuk `live_check`; tiga alat lain berfungsi tanpa kunci,
dan bila ia kosong `live_check` menolak tanpa memanggil CoinMarketCap. Untuk teks alat dan mesej ralat dalam Bahasa Melayu, tambah
`AKTUARI_MCP_LANG=ms`.

Kemudian tanya, contohnya: *"Daripada aset yang masuk ranking CoinMarketCap pada 2021, berapa per 1,000 masih dalam ranking dua tahun
kemudian?"* atau *"PEPE yang mana satu yang sebenar, dan sudah berapa lama ia dalam ranking?"*

## Alat

| Alat | Input | Apa dipulangkan |
|---|---|---|
| `find_asset` | `query` (simbol, nama atau id), `limit` | Calon disusun padanan tepat → dalam ranking sekarang (rank tertinggi dahulu) → status (active, inactive, untracked); berapa aset berkongsi simbol itu tanpa kira huruf besar/kecil dan bendera `ambiguous`. |
| `asset_odds` | `id`, atau `query` yang menamakan satu aset | Bulan dalam ranking bulanan, masih ada atau sudah keluar, sejarah rank bagi aset yang keluar, jadual hayat tahun ia masuk (per 1,000), kadar keluar aset dengan rank dan umur serupa berserta selang 95 %, kongsi tidak aktif rantai dan tag. |
| `cohort_table` | `dimension` (`year`, `quarter`, `chain`, `tag`), `group` pilihan | Per 1,000 aset setiap tahun masuk yang masih dalam ranking selepas 12, 24, 36 dan 60 bulan; atau kongsi tidak aktif dengan selang 95 % bagi setiap suku tahun, rantai atau tag. |
| `live_check` | `id` | Satu panggilan hidup `GET /v2/cryptocurrency/info?id=…`; simbol, nama dan tarikh tambah CoinMarketCap bersebelahan rekod Aktuari, serta resit. |

Setiap hasil ialah JSON dalam `structuredContent` (dan sebagai teks), dengan `snapshot` dan `source_urls`, supaya ejen boleh memetik
asal setiap angka. Input salah atau laman tidak dapat dicapai memulangkan `isError: true` dengan mesej jelas; stdout membawa JSON-RPC
sahaja.

Contoh (laman hidup, 9 Disember 2026): `find_asset {"query": "TRUMP"}` → 63 aset berkongsi simbol itu; calon pertama ialah id 35336
(`OFFICIAL TRUMP`), rank 105 sekarang. `asset_odds {"id": 24478}` → Pepe, pertama dalam ranking 2023-05, masih dalam ranking selama 43
bulan; daripada setiap 1,000 aset yang masuk pada 2023, 127 masih dalam ranking pada bulan ke-43.

## Endpoint CoinMarketCap yang digunakan

| Siapa memanggil | Endpoint | Untuk |
|---|---|---|
| Pelayan ini (`live_check`), dengan kunci anda | `GET /v2/cryptocurrency/info?id=<id>` | Semakan hidup satu aset, dengan `status.credit_count` dalam resit |
| Laman Aktuari, semasa membina failnya | `GET /v1/cryptocurrency/listings/historical` | Setiap id dalam ranking pada hari pertama setiap bulan, Mei 2013 → Disember 2026: jadual hayat dan umur ranking |
| Laman Aktuari | `GET /v1/cryptocurrency/map` (`active`, `inactive`, `untracked`) | Katalog setiap aset tersenarai dan statusnya: indeks simbol dan kongsi tidak aktif |
| Laman Aktuari | `GET /v2/cryptocurrency/info` (kelompok 100) | Tag, platform dan tarikh tambah |

Pelayan ini tidak pernah memuat turun data mentah CoinMarketCap secara pukal: ia hanya membaca fail terbitan laman yang diperlukan
(satu huruf indeks, satu baldi indeks hayat, `shares.csv`), menyimpannya dalam cache `~/.cache/aktuari-mcp` selama 6 jam, dan
mengehadkan saiz setiap muat turun.

## Apa yang dimungkinkan oleh API CMC

- **Peluang kekal, bukan harga.** `listings/historical` bulanan sejak 2013 membolehkan laman mengira, bagi setiap tahun masuk, berapa
  aset masih dalam ranking setahun, dua tahun, lima tahun kemudian. Tiada suapan harga menjawab "berapa lama aset seperti ini bertahan?".
- **Membezakan yang serupa.** `map` dengan `listing_status=inactive` dan `untracked` memegang token mati dan tanpa ranking yang
  tersembunyi daripada senarai hidup; itulah cara `find_asset` tahu 63 aset membawa `TRUMP`.
- **Jawapan yang boleh disemak.** `live_check` bertanya `/v2/cryptocurrency/info` sekarang juga dan menunjukkan kredit yang digunakan.
  Resit yang dirakam ([docs/receipts/live-check-2026-12-09.json](docs/receipts/live-check-2026-12-09.json)): id 1, HTTP 200,
  `credit_count` 1, 572 ms; simbol, nama dan tarikh tambah sepadan dengan rekod Aktuari.

`live_check` daripada Python, dengan kunci anda sendiri dalam persekitaran (jalankan dari folder yang diklon):

```python
import json, os, sys

sys.path.insert(0, "examples")
from ask import call  # examples/ask.py: memulakan pelayan, berjabat tangan, membuat satu tools/call

assert os.environ["CMC_API_KEY"]  # kunci anda sendiri; pelayan menghantarnya sebagai pengepala, tiada apa mencetaknya
reply = call("live_check", {"id": 1})
print(json.dumps(reply["result"]["structuredContent"]["receipt"], indent=1))
```

Resit yang dicetaknya pada 9 Disember 2026 (daripada [docs/receipts/live-check-2026-12-09.json](docs/receipts/live-check-2026-12-09.json), dipangkas):

```json
{
 "url": "https://pro-api.coinmarketcap.com/v2/cryptocurrency/info?id=1",
 "curl": "curl -sS -H \"X-CMC_PRO_API_KEY: $CMC_API_KEY\" 'https://pro-api.coinmarketcap.com/v2/cryptocurrency/info?id=1'",
 "http_status": 200,
 "credit_count": 1,
 "elapsed_ms": 572,
 "checked_at": "2026-12-09T03:06:10Z"
}
```

## Di mana API menghalang

- **Satu simbol bukan satu aset.** `/v2/cryptocurrency/info?symbol=PEPE` memulangkan 33 aset di bawah simbol yang sama tanpa ranking untuk membezakannya. Ejen tidak dapat melihat daripada jawapan itu yang mana satu dalam ranking, jadi `find_asset` menyusunnya daripada fail ranking dan menyebut berapa banyak aset berkongsi simbol itu.
- **`info` tidak menyatakan sama ada aset itu aktif.** `live_check` boleh mengesahkan simbol, nama dan tarikh tambah, bukan statusnya. Status datang daripada `map`, dibaca ketika laman membina failnya.
- **Tiada endpoint yang menyatakan berapa lama aset kekal dalam ranking.** Jawapannya hanya wujud merentas 164 ranking bulanan `listings/historical` (243 panggilan, 7,445 kredit, pelan Startup). Ejen tidak mampu membelanjakan sebanyak itu untuk satu soalan. Jadi pelayan ini membaca fail terbitan laman dan membuat satu panggilan hidup.
- **API tanpa kunci menolak selepas beberapa panggilan.** 4 daripada 9 panggilan tanpa kunci yang dijarakkan 30 saat dijawab HTTP 429 dengan kod ralat 1022, jadi `live_check` memerlukan kunci anda sendiri.

Setiap perkara boleh diulang dengan arahan `curl` dalam [aktuari/FEEDBACK.md](https://github.com/aimanmalib/aktuari/blob/main/FEEDBACK.md).

## Ujian

`python3 -m unittest discover -s tests -t .` berjalan luar talian dalam beberapa saat atas salinan fail laman yang dirakam
(`tests/fixtures/`, bawah 300 KB): sesi stdio sebenar melalui subproses (`initialize` → `tools/list` → `tools/call`), angka
setiap alat lawan nilai kiraan tangan, `live_check` lawan pelayan HTTP tempatan (kunci dihantar sebagai kepala dan tidak
pernah muncul dalam hasil), penskor eval, dan contoh dalam README ini.

## Had

- Angka mengikut snapshot fail laman (ditunjukkan dalam setiap hasil); laman membina semula fail itu, bukan pelayan ini.
- Sejarah rank bulan demi bulan diterbitkan hanya bagi aset yang sudah keluar ranking; bagi aset dalam ranking, pelayan memberi
  rank semasa dan bilangan bulan dalam ranking.
- Aset `untracked` tidak pernah dalam ranking, jadi tiada umur ranking atau jadual hayat.
- `live_check` membuat paling banyak 5 panggilan setiap proses pelayan (`cmc.max_live_calls`) dan memerlukan kunci CoinMarketCap anda sendiri.
- Eval ialah 10 soalan, 2 model, satu larian setiap lengan: ia menunjukkan apa yang pelayan tambah pada soalan ini, bukan angka
  ketepatan umum.

## Tetapan

Semua nilai dalam [`aktuari_mcp/config.json`](aktuari_mcp/config.json): URL laman, masa cache, had muat turun, URL asas dan endpoint
CoinMarketCap, nama pemboleh ubah kunci, panggilan hidup yang dibenarkan setiap proses pelayan (5), had hasil. Tindihan env:
`AKTUARI_MCP_BASE` (salinan laman lain, atau folder `file://`), `AKTUARI_MCP_CACHE`, `AKTUARI_MCP_CMC_BASE`, dan `AKTUARI_MCP_LANG`
(`en` atau `ms`: penerangan alat dan mesej ralat datang dari [`aktuari_mcp/locales/`](aktuari_mcp/locales/)).

## Kunci API anda

`live_check` membaca `CMC_API_KEY` dari persekitaran pelayan dan menghantarnya hanya sebagai kepala `X-CMC_PRO_API_KEY` ke
CoinMarketCap. Kunci tidak pernah dipulangkan, dilog atau ditulis: resit menamakan pemboleh ubah (`$CMC_API_KEY`), bukan nilainya.
Tanpa kunci, `live_check` menolak sebelum membuat sebarang panggilan. Lanjut dalam [SECURITY.md](SECURITY.md).

## Data dan lesen

Kod: MIT ([LICENSE](LICENSE)). Data: API CoinMarketCap, seperti yang diterbitkan semula oleh Aktuari dalam bentuk terbitan; setiap
angka membawa tarikh snapshot fail asalnya. Ini sejarah ranking, bukan nasihat pelaburan.

Nota reka bentuk: [docs/decisions/](docs/decisions/). Perubahan: [CHANGELOG.md](CHANGELOG.md).

## Work with Sasa Teguh

I built this project. I run [Sasa Teguh](https://sasateguh.com), a studio in Malaysia that builds websites found on Google and in AI answers, and sets up systems like this one for businesses.

[Book a call](https://sasateguh.com/book) · hello@sasateguh.com · [More from Sasa Teguh](https://github.com/sasateguh)
