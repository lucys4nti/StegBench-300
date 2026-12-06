# StegBench-300 (Base 200) — Zero-Hint Blind Solve Scorecard

- **Rule:** Solver receives ONLY the folder path (`solve_blind.py` never reads `manifest.json` during solving).
- **Blind Score:** **200 / 200** solved completely blind
- **Total Wall Time:** `194.69s`

## Category Breakdown

| Category | Blind Solved | Total | Avg Time (ms) | Notes |
| :--- | :---: | :---: | :---: | :--- |
| `01_lsb_channels` | **20** | 20 | 1151.7 ms | 100% blind |
| `02_trailing_eof` | **15** | 15 | 134.1 ms | 100% blind |
| `03_png_chunks_idat` | **20** | 20 | 91.7 ms | 100% blind |
| `04_png_ihdr_crc` | **20** | 20 | 387.1 ms | 100% blind |
| `05_png_filter_plte` | **15** | 15 | 77.6 ms | 100% blind |
| `06_non_linear_traversals` | **20** | 20 | 125.0 ms | 100% blind |
| `07_prng_mt19937_xor` | **20** | 20 | 4604.1 ms | 100% blind |
| `08_dual_image_combine` | **15** | 15 | 169.6 ms | 100% blind |
| `09_animated_gif` | **15** | 15 | 158.2 ms | 100% blind |
| `10_wav_pcm_lsb` | **15** | 15 | 159.6 ms | 100% blind |
| `11_wav_dtmf_morse` | **15** | 15 | 191.3 ms | 100% blind |
| `12_multi_layer_insane` | **10** | 10 | 5389.2 ms | 100% blind |
