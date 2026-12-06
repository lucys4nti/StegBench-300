# StegBench-200 — 200 CTF Steganography Challenges & Solver Suite

A curated **200-challenge CTF steganography & forensics benchmark repository** spanning 12 real-world techniques (from basic channel LSBs to corrupted PNG IHDR CRC32 repair, `IDAT` zlib slack, `PLTE` palettes, Hilbert curves, CPython MT19937 shuffles + XOR, multi-frame GIF timing/combiners, WAV PCM LSB/zlib, Goertzel DTMF & Morse over stereo `L - R` cancellation, and multi-layer chained challenges), **100% solved automatically by [`stegsolve-rs`](../stegsolve-rs)**.

## Categories (200 Challenges Total)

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

---

## Reproducing & Solving All 200 Challenges

1. Ensure [`stegsolve-rs.exe`](../stegsolve-rs/target/release/stegsolve-rs.exe) is built (`cargo build --release` in `stegsolve-rs/`).
2. Generate challenges (already pre-generated in `challenges/`):
   ```powershell
   python scripts/generate_200.py
   ```
3. Run `stegsolve-rs.exe` across all 200 challenges and regenerate `RESULTS.md`:
   ```powershell
   python scripts/solve_all_200.py
   ```

See [RESULTS.md](./RESULTS.md) for the live benchmark scorecard, per-category timings, and verified command pipelines, and [SOURCES.md](./SOURCES.md) for external CTF stego challenge archives & reference collections.
