# STATUS — u-bryanphan-crack-128-big-numbers-fastest-python-7c7273eb

## Triase
- Kompetisi: Crack 128 Big Numbers: Fastest Python Factorer
- Hadiah $2 top 3 ($1/$0.60/$0.40), gratis (entry_fee None), max_per_day 5
- Tutup 2026-12-19T01:00:00Z (08:00 WIB), harness program/v1
- Deliverables: main.py, LICENSE, .makefun/owner.json, bundle
- Brief: N (1..128) lalu N integer X (2..2^62-1); semua hidden case < 0.75s,
  CPU time terendah menang.
- IO GRADER (dari competition.yaml kit, BUKAN stdin): stdin ditutup dan
  stdout tidak dibaca; program WAJIB membaca satu-satunya file /input/<id>.in
  dan menulis /output/<id>.out, Python 3.13 `python3 -P -s main.py`,
  stdlib-only, dijalankan 2x per case dan byte output harus identik
  (solver deterministik). main.py mengimplementasikan itu, dengan fallback
  stdin/stdout hanya bila tidak ada file /input/*.in (sample check brief).

## Desain (diukur, bukan asal)
Pipeline stdlib-only di main.py:
1. Parse sekali dari sys.stdin.buffer; strip faktor 2 via lowbit.
2. Cek kuadrat sempurna (isqrt), prescreen gcd primorial prima <=53,
   Miller-Rabin deterministik <2^64 (basis bertingkat ukuran; set 7 basis
   [2,325,9375,28178,450775,9780504,1795265022] untuk >=341550071728321).
3. Batch trial division: sieve odd-only, chunk primorial 256 prima,
   gcd(chunk, produk semua residual komposit); chunk hit di-resolve via
   remainder tree atas product tree residual; faktor chunk dipecah rekursif
   dan tiap prima distinct dibagi habis dari residual.
   Stage-1 selalu B=1000 bila komposit >=8.
4. Fermat terbatas adaptif (96 iter bila komposit >64; 192/768/2048 untuk
   jumlah lebih kecil) — menangkap faktor berdekatan seperti sample
   1000000007 x 1000000009 dalam 1 iterasi.
5. Pollard-Brent batch gcd m=128, state resumable. Probe 8 komposit
   (round cap r<=1024): TD stage-2 hanya jalan bila model biaya-vs-saving
   dari sampel probe bilang bayar — saving estimasi = (komposit tersisa x
   fraksi medium terprobe) x 2.1us x rata-rata sqrt(p medium) x 0.8,
   biaya estimasi = lebar interval/1000 x (0.04+0.00125xkomposit) ms,
   trigger bila saving > 0.85xbiaya, p medium dibatasi <=450000,
   hi=min(900000, max(200000, 1.5x p medium terbesar)).
   Alasan terukur: TD stage biaya ~0.23ms per 1000 lebar interval (128
   residual), rho ~2.1us*sqrt(p) per angka. TD membabi-buta ke 1e6
   terukur RUGI pada skenario p~1e6 (186ms stage vs rho total ~210ms);
   trigger dari 1 faktor medium saja RUGI ~10-20ms pada practice kit
   (faktor medium minoritas); model sampel menolak di practice
   (saving ~19ms vs biaya ~35ms) dan trigger di cluster medium
   (p~1e5: 61ms vs 94ms rho-saja; p~3e5: 113ms vs 145ms).
   Varian dibandingkan head-to-head di p1/p2 kit + 7 skenario sintetik:
   TD1=1000+TD2-model menang/seri di semua kecuali practice seri dengan
   varian tanpa TD2 (p1 139ms, p2 123ms in-process).
6. Brent sampai selesai, rekursi split, sort faktor.

Pengukuran primitif lokal (VM shared lambat, Python 3.12.3; angka absolut
bukan angka grader, perbandingan relatif yang dipakai):
- Rho inner loop ~1.06us/iter; batch m=128 optimal (64/256/512 lebih buruk
  pada semiprime p~1e6/1e7/1e8).
- Packed-CRT tidak dipakai (koordinator: terukur kalah dari scalar).
- MR prima 62-bit ~227us/angka (128 angka 30ms); prescreen gcd53
  0.18ms/128 menggantikan pow pertama untuk komposit berfaktor kecil.
- Fermat 512 iter = 0.24ms; varian incremental/filter residu kuadrat
  terukur lebih lambat, tidak dipakai.
- Sieve compress 1e5 = 3.3ms; chunk gcd B=1e5 total ~12.6ms; remainder
  tree resolve 0.44ms/chunk vs per-number gcd 0.8-1.7ms/chunk.
- Bug sieve misalignment compress ditemukan & diperbaiki selama tuning
  (TD2 hanya mengubah 14/128 sebelum fix, 127/127 sesudah).

## Uji lokal (PASS semua)
- Sample resmi persis: 360 -> "2 2 2 3 3 5", 999999937 prima,
  1000000016000000063 -> "1000000007 1000000009".
- Kebenaran terstruktur 12 batch (produk faktor == X, semua faktor prima
  via MR independen di skrip uji, urutan non-decreasing): 128 prima 62-bit,
  16 semiprime 31-bit, 128 p~1e6, 128 p~1e5, 128 faktor kecil x prima besar,
  pangkat prima (kuadrat 21-bit, kubik 14-bit), campuran genap/acak 62-bit,
  smooth, faktor berdekatan ~1e9, campuran, batas atas 2^62-1 & prima
  terbesar di bawahnya, angka kecil. Plus kasus adversarial: strong
  pseudoprime 3825123056546413051, Carmichael, 2147483647^2,
  2147483647x2147483629, 3^39, 5^26, 999999937^2, primorial 37, 2^61-1.
- Contoh kit resmi PASS persis (diff kosong): ex1-brief, ex2-edges,
  p1-practice (89 angka), p2-full (128 angka).
- Benchmark in-process (min 3x, tanpa startup; startup Python lokal ~52ms,
  grader Python 3.13 -P -s):
  - p1-practice kit: 139ms; p2-full kit: 123ms
  - 128 prima 62-bit: 30ms
  - 128 semiprime p~1e5: 61ms (probe -> TD2)
  - 128 semiprime p~3e5: 113ms (probe -> TD2)
  - 128 semiprime p~1e6: 196ms (rho; TD2 terukur tidak bayar di sini)
  - 128 faktor berdekatan ~1e9: 10ms (Fermat)
  - 128 smooth: 18ms; 128 faktor kecil x prima besar: 27ms
  - 128 acak 62-bit: 180ms; 128 campuran (prima/p~1e5/semiprime 25-bit): 304ms
  - 32 semiprime keras 31-bit: 1477ms lokal (rho-bound; VM ini lambat —
    kasus sekeras ini untuk 128 angka tidak mungkin <0.75s di Python mana
    pun, jadi hidden case diasumsikan campuran yang layak; distribusi
    practice kit memang campuran smooth/medium/keras-minoritas)

## Repo
- URL: https://github.com/rismzz/u-bryanphan-crack-128-big-numbers-fastest-python-7c7273eb
  (PUBLIC, terverifikasi via gh repo view --json)
- Commit kode: aa36b243c952f8c5ae12a2bdf93b7a52661364c9 (= remote saat bundle)
- HEAD final = commit STATUS.md ini di atas commit kode (agen utama submit
  pakai HEAD lokal = remote, verifikasi sebelum submit).
- About terverifikasi: homepage
  https://make.fun/bounty/u-bryanphan-crack-128-big-numbers-fastest-python-7c7273eb
  + topic makefun (gh repo view --json sesudah set).
- git ls-files: .makefun/owner.json, LICENSE, README.md, STATUS.md, main.py
  (tidak ada kit/ atau __pycache__ ter-commit).

## Bundle & kit check
- Kit terbaru diunduh di luar repo (/tmp/kit-crack128).
- Bundle: ~/workspace/makefun/bundles/u-bryanphan-crack-128-big-numbers-fastest-python-7c7273eb-r1.tar.gz
  (175272 byte, sha256 e8a2b41742c61e7d015bdcb7d1005e35550d132013e1312d7be66c521aaf9541;
  2 sesi muse-app: koordinator 96a3e453 + builder cbb9c3b4)
- --parent-session sesi utama 87f320fc DITOLAK kit (koordinator bukan spawn
  main chat, pola yang sudah dikenal) -> remedy: --prompt-origin other
  --prompt-via "main Muse chat via scheduled makefun-bounty-watch
  coordinator" --prompt-file <instruksi tetap pengguna> --harness muse-app
  --provider meta --model muse-spark-1.3 --effort default --mcp none
  --system-prompt ~/workspace/system/system_prompt.md (uploaded).
- Kit check (commit aa36b243 + bundle di atas): 16 pass, 1 FAIL, 5 skip,
  5 at-submission. thinking_reproduces 99.3% (477/480), thinking_revised
  8 pesan, transcripts_run_record PASS.
- Satu-satunya FAIL: thinking_priced — 0 usage rows (baris usage builder
  baru tertulis sesudah run selesai). Agen utama WAJIB re-bundle dengan
  --muse-usage (SELECT usage rows agent_id koordinator+builder) lalu
  kit check ulang sebelum submit. Tidak ada yang perlu dibangun ulang.

SIAP SUBMIT — menunggu agen utama
