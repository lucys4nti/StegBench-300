# StegBench-300 (Base 200) — Automated `stegsolve-rs` Benchmark Results

- **Solver Binary:** `stegsolve-rs.exe`
- **Score:** **200 / 200** solved
- **Total Wall Time:** `20.79s`

## Breakdown by Category

| Category | Solved | Total | Avg Time (ms) |
| :--- | :---: | :---: | :---: |
| `01_lsb_channels` | **20** | 20 | 82.8 ms |
| `02_trailing_eof` | **15** | 15 | 140.6 ms |
| `03_png_chunks_idat` | **20** | 20 | 87.0 ms |
| `04_png_ihdr_crc` | **20** | 20 | 159.2 ms |
| `05_png_filter_plte` | **15** | 15 | 75.9 ms |
| `06_non_linear_traversals` | **20** | 20 | 85.0 ms |
| `07_prng_mt19937_xor` | **20** | 20 | 82.7 ms |
| `08_dual_image_combine` | **15** | 15 | 143.8 ms |
| `09_animated_gif` | **15** | 15 | 103.5 ms |
| `10_wav_pcm_lsb` | **15** | 15 | 67.1 ms |
| `11_wav_dtmf_morse` | **15** | 15 | 82.7 ms |
| `12_multi_layer_insane` | **10** | 10 | 149.3 ms |

## Sample Solved Challenges (First 20 + Insane Chain)

| ID | Category | Difficulty | Command Pipeline | Recovered Flag | Status |
| :---: | :--- | :--- | :--- | :--- | :---: |
| #001 | `01_lsb_channels` | Easy | `stegsolve-rs extract challenge.png --bits r0 --order rgba --carve` | `flag{sb200_001_r0}` | **PASS** |
| #002 | `01_lsb_channels` | Easy | `stegsolve-rs extract challenge.png --bits g0 --order rgba --carve` | `flag{sb200_002_g0}` | **PASS** |
| #003 | `01_lsb_channels` | Easy | `stegsolve-rs extract challenge.png --bits b0 --order rgba --carve` | `flag{sb200_003_b0}` | **PASS** |
| #004 | `01_lsb_channels` | Easy | `stegsolve-rs extract challenge.png --bits a0 --order rgba --carve` | `flag{sb200_004_a0}` | **PASS** |
| #005 | `01_lsb_channels` | Easy | `stegsolve-rs extract challenge.png --bits r0,g0,b0 --order rgba --carve` | `flag{sb200_005_rgb0}` | **PASS** |
| #006 | `01_lsb_channels` | Easy | `stegsolve-rs extract challenge.png --bits b0,g0,r0 --order bgr --carve` | `flag{sb200_006_bgr0}` | **PASS** |
| #007 | `01_lsb_channels` | Easy | `stegsolve-rs extract challenge.png --bits r0,g0,b0,a0 --order rgba --carve` | `flag{sb200_007_rgba0}` | **PASS** |
| #008 | `01_lsb_channels` | Medium | `stegsolve-rs extract challenge.png --bits r0 --order rgba --carve --col-major` | `flag{sb200_008_r0_col}` | **PASS** |
| #009 | `01_lsb_channels` | Medium | `stegsolve-rs extract challenge.png --bits r0,g0,b0 --order rgba --carve --col-major` | `flag{sb200_009_rgb0_col}` | **PASS** |
| #010 | `01_lsb_channels` | Medium | `stegsolve-rs extract challenge.png --bits r1 --order rgba --carve` | `flag{sb200_010_r1}` | **PASS** |
| #011 | `01_lsb_channels` | Medium | `stegsolve-rs extract challenge.png --bits g1 --order rgba --carve` | `flag{sb200_011_g1}` | **PASS** |
| #012 | `01_lsb_channels` | Medium | `stegsolve-rs extract challenge.png --bits b2 --order rgba --carve` | `flag{sb200_012_b2}` | **PASS** |
| #013 | `01_lsb_channels` | Medium | `stegsolve-rs extract challenge.png --bits a1 --order rgba --carve` | `flag{sb200_013_a1}` | **PASS** |
| #014 | `01_lsb_channels` | Medium | `stegsolve-rs extract challenge.png --bits g0 --order rgba --carve --lsb-bytes` | `flag{sb200_014_g0_lsbbytes}` | **PASS** |
| #015 | `01_lsb_channels` | Medium | `stegsolve-rs extract challenge.png --bits b0 --order rgba --carve --lsb-bytes` | `flag{sb200_015_b0_lsbbytes}` | **PASS** |
| #191 | `12_multi_layer_insane` | Insane | `stegsolve-rs repair-png challenge_broken.png --out fixed.png -> stegsolve-rs extract fixed.png --bits r0 --traversal mt19937 --seed 9001 --xor-bruteforce` | `flag{sb200_insane_191}` | **PASS** |
| #192 | `12_multi_layer_insane` | Insane | `stegsolve-rs repair-png challenge_broken.png --out fixed.png -> stegsolve-rs extract fixed.png --bits r0 --traversal mt19937 --seed 9112 --xor-bruteforce` | `flag{sb200_insane_192}` | **PASS** |
| #193 | `12_multi_layer_insane` | Insane | `stegsolve-rs repair-png challenge_broken.png --out fixed.png -> stegsolve-rs extract fixed.png --bits r0 --traversal mt19937 --seed 9223 --xor-bruteforce` | `flag{sb200_insane_193}` | **PASS** |
| #194 | `12_multi_layer_insane` | Insane | `stegsolve-rs repair-png challenge_broken.png --out fixed.png -> stegsolve-rs extract fixed.png --bits r0 --traversal mt19937 --seed 9334 --xor-bruteforce` | `flag{sb200_insane_194}` | **PASS** |
| #195 | `12_multi_layer_insane` | Insane | `stegsolve-rs repair-png challenge_broken.png --out fixed.png -> stegsolve-rs extract fixed.png --bits r0 --traversal mt19937 --seed 9445 --xor-bruteforce` | `flag{sb200_insane_195}` | **PASS** |
| #196 | `12_multi_layer_insane` | Insane | `stegsolve-rs repair-png challenge_broken.png --out fixed.png -> stegsolve-rs extract fixed.png --bits r0 --traversal mt19937 --seed 9556 --xor-bruteforce` | `flag{sb200_insane_196}` | **PASS** |
| #197 | `12_multi_layer_insane` | Insane | `stegsolve-rs repair-png challenge_broken.png --out fixed.png -> stegsolve-rs extract fixed.png --bits r0 --traversal mt19937 --seed 9667 --xor-bruteforce` | `flag{sb200_insane_197}` | **PASS** |
| #198 | `12_multi_layer_insane` | Insane | `stegsolve-rs repair-png challenge_broken.png --out fixed.png -> stegsolve-rs extract fixed.png --bits r0 --traversal mt19937 --seed 9778 --xor-bruteforce` | `flag{sb200_insane_198}` | **PASS** |
| #199 | `12_multi_layer_insane` | Insane | `stegsolve-rs repair-png challenge_broken.png --out fixed.png -> stegsolve-rs extract fixed.png --bits r0 --traversal mt19937 --seed 9889 --xor-bruteforce` | `flag{sb200_insane_199}` | **PASS** |
| #200 | `12_multi_layer_insane` | Insane | `stegsolve-rs repair-png challenge_broken.png --out fixed.png -> stegsolve-rs extract fixed.png --bits r0 --traversal mt19937 --seed 10000 --xor-bruteforce` | `flag{sb200_insane_200}` | **PASS** |
