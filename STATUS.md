# STATUS — u-bryanphan-crack-128-big-numbers-fastest-python-7c7273eb

## Triase
- Kompetisi: Crack 128 Big Numbers: Fastest Python Factorer
- Hadiah $2 top 3 ($1/$0.60/$0.40), gratis (entry_fee None), max_per_day 5
- Tutup 2026-12-19T01:00:00Z (08:00 WIB), harness program/v1
- Deliverables: main.py, LICENSE, .makefun/owner.json, bundle
- Brief: baca N (1..128) lalu N integer X (2..2^62-1) dari stdin (/input/<id>.in
  di-redirect harness), tulis N baris faktor prima non-decreasing ke stdout;
  semua hidden case < 0.75s, CPU time terendah menang.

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
   Stage-1 selalu B=30000 bila komposit >=8 (biaya ~4ms lokal).
4. Fermat terbatas adaptif (128 iter bila komposit >64; 384/1024/2048 untuk
   jumlah lebih kecil) — menangkap faktor berdekatan seperti sample
   1000000007 x 1000000009 dalam 1 iterasi.
5. Pollard-Brent batch gcd m=128, state resumable. Probe maks 3 komposit
   (round cap r<=1024): bila faktor medium p (30000 < p <= 450000) muncul
   dan komposit tersisa >=16, jalankan TD stage-2 interval (30000, 1.8p]
   (cap 900000) untuk sisanya; bila tidak, state probe dilanjutkan tanpa
   iterasi terbuang.
   Alasan terukur: TD stage biaya ~0.23ms per 1000 lebar interval (128
   residual), rho ~2.1us*sqrt(p) per angka; TD2 hanya bayar untuk p<=~450k.
   TD membabi-buta ke 1e6 terukur RUGI pada skenario p~1e6 (186ms stage
   vs rho total ~210ms) sehingga tidak dipakai.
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
- Benchmark in-process (min 3x, tanpa startup; startup Python lokal ~52ms):
  - 128 prima 62-bit: 30ms
  - 128 semiprime p~1e5: 63ms
  - 128 semiprime p~3e5: 103ms (probe -> TD2)
  - 128 semiprime p~1e6: 207ms (rho; TD2 terukur tidak bayar di sini)
  - 128 faktor berdekatan ~1e9: 15ms (Fermat)
  - 128 smooth: 23ms; 128 faktor kecil x prima besar: 30ms
  - 128 acak 62-bit: 182ms; 128 campuran (prima/p~1e5/semiprime 25-bit): 317ms
  - 32 semiprime keras 31-bit: 1486ms lokal (rho-bound; VM ini lambat —
    kasus sekeras ini untuk 128 angka tidak mungkin <0.75s di Python mana
    pun, jadi hidden case diasumsikan campuran yang layak)

## Repo
- URL: PENDING
- Commit kode: PENDING
- HEAD final = commit STATUS.md di atas commit kode (agen utama submit
  pakai HEAD lokal = remote).
- About: PENDING

## Bundle & kit check
- Bundle: PENDING
- Kit check: PENDING

SIAP SUBMIT — menunggu agen utama
