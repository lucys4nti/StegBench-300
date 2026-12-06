# StegBench-300 — 300 CTF Steganography Challenges & Solver Suite

A curated **300-challenge CTF steganography & forensics benchmark repository** (`200` core challenges + `100` Hard/Ultimate challenges) spanning 19 real-world techniques (from basic channel LSBs to corrupted PNG IHDR CRC32 repair, `IDAT` zlib slack, shuffled `IDAT` chunks, `PLTE` palettes, JPEG `DQT`/post-EOI, Hilbert curves, CPython MT19937 shuffles + PRNG XOR streams, Wu-Tsai PVD, zero-width/SNOW text, multi-frame GIF timing/combiners, WAV PCM LSB/zlib, Goertzel DTMF & Morse over stereo `L - R` cancellation, and 4-layer chained challenges), **300/300 solved blind automatically by [`stegsolve-rs`](https://github.com/lucys4nti/stegsolve-rs)**.

## Core 200 Categories (`#001`–`#200`)

| # | Folder | Vector | Count | Difficulty |
| :---: | :--- | :--- | :---: | :--- |
| 01 | `challenges/01_lsb_channels` | R/G/B/A bits `0..3`, BGR order, col-major, LSB bytes | 20 | Easy–Medium |
| 02 | `challenges/02_trailing_eof` | Trailing PNG/JPEG EOF bytes & compressed tails | 15 | Easy–Medium |
| 03 | `challenges/03_png_chunks_idat` | `zTXt` zlib chunks, custom chunks, `IDAT` slack & XOR | 20 | Medium–Hard |
| 04 | `challenges/04_png_ihdr_crc` | Tampered IHDR Width/Height CRC32 repair + hidden lower canvas | 20 | Hard |
| 05 | `challenges/05_png_filter_plte` | PNG scanline filter-byte stego & indexed `PLTE` palette LSBs | 15 | Hard |
| 06 | `challenges/06_non_linear_traversals` | Hilbert Curve, Inward Spiral, ZigZag & RGB Parity `(R^G^B)&1` | 20 | Hard |
| 07 | `challenges/07_prng_mt19937_xor` | CPython `random.seed(N)` MT19937 shuffles + XOR key brute-force | 20 | Hard |
| 08 | `challenges/08_dual_image_combine` | Dual-image shares (`XOR`, `AbsDiff`, `Add`, `Sub`) | 15 | Medium |
| 09 | `challenges/09_animated_gif` | GIF frame timing delays & multi-frame split mask assembly | 15 | Hard |
| 10 | `challenges/10_wav_pcm_lsb` | 16-bit WAV PCM LSBs (`1–2` bits) & zlib-compressed streams | 15 | Medium–Hard |
| 11 | `challenges/11_wav_dtmf_morse` | Mono & stereo `L - R` cancelled DTMF + Morse code audio | 15 | Medium–Hard |
| 12 | `challenges/12_multi_layer_insane` | Broken PNG `IHDR` CRC -> MT19937 shuffle -> XOR payload chain | 10 | **Insane** |

### Hard-100 Ultimate CTF Expansion (`#201`–`#300`)

| # | Folder | Vector | Count | Difficulty |
| :---: | :--- | :--- | :---: | :--- |
| 13 | `hard_100/13_shuffled_idat` | Permuted multi-chunk PNG `IDAT` zlib streams | 15 | Hard |
| 14 | `hard_100/14_swapped_palette` | Camouflaged/all-black/scrambled `PLTE` indexed PNGs | 15 | Hard |
| 15 | `hard_100/15_jpeg_forensics` | JPEG `DQT` quantization LSBs, `COM` comments & post-`EOI` zlib | 15 | Hard |
| 16 | `hard_100/16_prng_xor_stream` | CPython `random.getrandbits(8)` PRNG XOR keystreams | 15 | **Insane** |
| 17 | `hard_100/17_wu_tsai_pvd` | Wu-Tsai Pixel Value Differencing (PVD) | 10 | Hard |
| 18 | `hard_100/18_unicode_snow_text` | Unicode Zero-Width (`\u200B`/`\u200C`) & SNOW trailing whitespace | 15 | Hard |
| 19 | `hard_100/19_ultimate_nightmares` | 4-Layer: Broken `IHDR` CRC + Shuffled `IDAT`s + MT19937 + XOR | 15 | **Ultimate** |

---

## Reproducing & Zero-Hint Blind Benchmarks (**300 / 300 Solved Blind**)

1. Grab the standalone [`stegsolve-rs` release binary](https://github.com/lucys4nti/stegsolve-rs/releases/latest) for your OS (or build from source with `cargo build --release` in [`stegsolve-rs`](https://github.com/lucys4nti/stegsolve-rs)):
   - **Windows (x64):** [`stegsolve-rs-windows-x86_64.zip`](https://github.com/lucys4nti/stegsolve-rs/releases/download/v0.3.0/stegsolve-rs-windows-x86_64.zip)
   - **Linux (x64):** [`stegsolve-rs-linux-x86_64.tar.gz`](https://github.com/lucys4nti/stegsolve-rs/releases/download/v0.3.0/stegsolve-rs-linux-x86_64.tar.gz)
   - **macOS (Apple Silicon `arm64`):** [`stegsolve-rs-macos-arm64.tar.gz`](https://github.com/lucys4nti/stegsolve-rs/releases/download/v0.3.0/stegsolve-rs-macos-arm64.tar.gz)
   - **macOS (Intel `x86_64`):** [`stegsolve-rs-macos-x86_64.tar.gz`](https://github.com/lucys4nti/stegsolve-rs/releases/download/v0.3.0/stegsolve-rs-macos-x86_64.tar.gz)
   - Put the binary on `PATH` (or in the repo root / set `STEGSOLVE_BIN=/path/to/stegsolve-rs`).
2. Run the **200-challenge** zero-hint blind suite (`BLIND_RESULTS.md`):
   ```powershell
   python scripts/solve_blind.py
   ```
3. Run the **100-challenge Hard/Ultimate** zero-hint blind suite (`HARD_100_RESULTS.md`):
   ```powershell
   python scripts/solve_hard_100_blind.py
   ```

Scorecards: [BLIND_RESULTS.md](./BLIND_RESULTS.md) (`200/200` blind), [HARD_100_RESULTS.md](./HARD_100_RESULTS.md) (`100/100` blind), [RESULTS.md](./RESULTS.md), and external challenge archives in [SOURCES.md](./SOURCES.md).
