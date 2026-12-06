# StegBench-200 — Zero-Hint Blind Solve Scorecard

- **Rule:** Solver receives ONLY the folder path (`solve_blind.py` never reads `manifest.json` during solving).
- **Blind Score:** **171 / 200** solved completely blind
- **Total Wall Time:** `196.89s`

## Category Breakdown

| Category | Blind Solved | Total | Avg Time (ms) | Notes |
| :--- | :---: | :---: | :---: | :--- |
| `01_lsb_channels` | **20** | 20 | 1141.4 ms | 100% blind |
| `02_trailing_eof` | **15** | 15 | 157.8 ms | 100% blind |
| `03_png_chunks_idat` | **20** | 20 | 104.0 ms | 100% blind |
| `04_png_ihdr_crc` | **20** | 20 | 378.5 ms | 100% blind |
| `05_png_filter_plte` | **15** | 15 | 85.3 ms | 100% blind |
| `06_non_linear_traversals` | **20** | 20 | 137.5 ms | 100% blind |
| `07_prng_mt19937_xor` | **1** | 20 | 4822.1 ms | Uses unknown secret MT19937 seeds |
| `08_dual_image_combine` | **15** | 15 | 197.1 ms | 100% blind |
| `09_animated_gif` | **15** | 15 | 170.5 ms | 100% blind |
| `10_wav_pcm_lsb` | **15** | 15 | 160.6 ms | 100% blind |
| `11_wav_dtmf_morse` | **15** | 15 | 171.3 ms | 100% blind |
| `12_multi_layer_insane` | **0** | 10 | 5076.8 ms | Uses unknown secret MT19937 seeds |
