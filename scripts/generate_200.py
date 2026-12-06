import json
import math
import os
import random
import shutil
import struct
import wave
import zlib
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
CHAL_ROOT = ROOT / "challenges"
MANIFEST_PATH = ROOT / "manifest.json"


def png_chunk(kind: bytes, data: bytes) -> bytes:
    return (
        struct.pack(">I", len(data))
        + kind
        + data
        + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)
    )


def build_raw_png(w: int, h: int, color_type: int, rows_bytes: bytes, extra_chunks=None, trailing: bytes = b"") -> bytes:
    ihdr = struct.pack(">IIBBBBB", w, h, 8, color_type, 0, 0, 0)
    idat = zlib.compress(rows_bytes)
    out = bytearray(b"\x89PNG\r\n\x1a\n")
    out.extend(png_chunk(b"IHDR", ihdr))
    if extra_chunks:
        for k, d in extra_chunks:
            out.extend(png_chunk(k, d))
    out.extend(png_chunk(b"IDAT", idat))
    out.extend(png_chunk(b"IEND", b""))
    out.extend(trailing)
    return bytes(out)


def h2xy(n: int, d_val: int):
    t = d_val
    x = y = 0
    s = 1
    while s < n:
        rx = 1 & (t // 2)
        ry = 1 & (t ^ rx)
        if ry == 0:
            if rx == 1:
                x, y = s - 1 - x, s - 1 - y
            x, y = y, x
        x += s * rx
        y += s * ry
        t //= 4
        s *= 2
    return x, y


def spiral_coords(w: int, h: int):
    coords = []
    top, bottom, left, right = 0, h - 1, 0, w - 1
    while top <= bottom and left <= right:
        for x in range(left, right + 1):
            coords.append((x, top))
        top += 1
        for y in range(top, bottom + 1):
            coords.append((right, y))
        right -= 1
        if top <= bottom:
            for x in range(right, left - 1, -1):
                coords.append((x, bottom))
            bottom -= 1
        if left <= right:
            for y in range(bottom, top - 1, -1):
                coords.append((left, y))
            left += 1
    return coords


def zigzag_coords(w: int, h: int):
    coords = []
    for y in range(h):
        xs = range(w) if y % 2 == 0 else range(w - 1, -1, -1)
        for x in xs:
            coords.append((x, y))
    return coords


def bytes_to_bits(data: bytes, lsb_bytes: bool = False):
    bits = []
    for b in data:
        rng = range(8) if lsb_bytes else range(7, -1, -1)
        for i in rng:
            bits.append((b >> i) & 1)
    return bits


def make_noise_rgba(w: int, h: int, seed: int) -> Image.Image:
    r = random.Random(seed)
    img = Image.new("RGBA", (w, h))
    px = img.load()
    for y in range(h):
        for x in range(w):
            px[x, y] = (r.randint(20, 235), r.randint(20, 235), r.randint(20, 235), 254 if r.random() > 0.5 else 255)
    return img


def embed_bits_coords(img: Image.Image, coords, channels, bit_pos: int, bits):
    px = img.load()
    bi = 0
    for x, y in coords:
        if bi >= len(bits):
            break
        p = list(px[x, y])
        for ch in channels:
            if bi >= len(bits):
                break
            p[ch] = (p[ch] & ~(1 << bit_pos)) | (bits[bi] << bit_pos)
            bi += 1
        px[x, y] = tuple(p)


def write_wav_samples(path: Path, samples, channels: int = 1, sr: int = 8000):
    with wave.open(str(path), "w") as wf:
        wf.setnchannels(channels)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(struct.pack("<" + "h" * len(samples), *samples))


DTMF_MAP = {
    "0": (941, 1336), "1": (697, 1209), "2": (697, 1336), "3": (697, 1477),
    "4": (770, 1209), "5": (770, 1336), "6": (770, 1477), "7": (852, 1209),
    "8": (852, 1336), "9": (852, 1477), "A": (697, 1633), "B": (770, 1633),
    "C": (852, 1633), "D": (941, 1633), "*": (941, 1209), "#": (941, 1477),
}

MORSE_MAP = {
    "A": ".-", "B": "-...", "C": "-.-.", "D": "-..", "E": ".", "F": "..-.",
    "G": "--.", "H": "....", "I": "..", "J": ".---", "K": "-.-", "L": ".-..",
    "M": "--", "N": "-.", "O": "---", "P": ".--.", "Q": "--.-", "R": ".-.",
    "S": "...", "T": "-", "U": "..-", "V": "...-", "W": ".--", "X": "-..-",
    "Y": "-.--", "Z": "--..",
    "0": "-----", "1": ".----", "2": "..---", "3": "...--", "4": "....-",
    "5": ".....", "6": "-....", "7": "--...", "8": "---..", "9": "----.",
}


def generate_all():
    if CHAL_ROOT.exists():
        shutil.rmtree(CHAL_ROOT)
    CHAL_ROOT.mkdir(parents=True, exist_ok=True)

    challenges = []
    cid = 0

    def next_dir(cat_folder: str, slug: str) -> Path:
        nonlocal cid
        cid += 1
        d = CHAL_ROOT / cat_folder / f"{cid:03d}_{slug}"
        d.mkdir(parents=True, exist_ok=True)
        return d

    # -----------------------------------------------------------------------
    # CAT 01 (20): Sequential & Channel-Masked LSB (001..020)
    # -----------------------------------------------------------------------
    cat01_specs = [
        ("r0", [0], 0, "row", False),
        ("g0", [1], 0, "row", False),
        ("b0", [2], 0, "row", False),
        ("a0", [3], 0, "row", False),
        ("rgb0", [0, 1, 2], 0, "row", False),
        ("bgr0", [2, 1, 0], 0, "row", False),
        ("rgba0", [0, 1, 2, 3], 0, "row", False),
        ("r0_col", [0], 0, "col", False),
        ("rgb0_col", [0, 1, 2], 0, "col", False),
        ("r1", [0], 1, "row", False),
        ("g1", [1], 1, "row", False),
        ("b2", [2], 2, "row", False),
        ("a1", [3], 1, "row", False),
        ("g0_lsbbytes", [1], 0, "row", True),
        ("b0_lsbbytes", [2], 0, "row", True),
        ("rgb0_lsbbytes", [0, 1, 2], 0, "row", True),
        ("r2_col", [0], 2, "col", False),
        ("a0_col", [3], 0, "col", False),
        ("r3", [0], 3, "row", False),
        ("b1_col", [2], 1, "col", False),
    ]
    for idx, (slug, chs, bitp, order, lsb_b) in enumerate(cat01_specs):
        d = next_dir("01_lsb_channels", slug)
        flag = f"flag{{sb200_{cid:03d}_{slug}}}"
        img = make_noise_rgba(64, 48, 1000 + cid)
        coords = (
            [(x, y) for y in range(48) for x in range(64)]
            if order == "row"
            else [(x, y) for x in range(64) for y in range(48)]
        )
        bits = bytes_to_bits(flag.encode() + b"\x00\x00", lsb_bytes=lsb_b)
        embed_bits_coords(img, coords, chs, bitp, bits)
        fpath = d / "challenge.png"
        img.save(fpath)
        bits_spec = ",".join(f"{'rgba'[c]}{bitp}" for c in chs)
        challenges.append({
            "id": cid, "category": "01_lsb_channels", "difficulty": "Easy" if bitp == 0 and not lsb_b and order == "row" else "Medium",
            "files": [str(fpath.relative_to(ROOT))], "flag": flag,
            "solver": {"mode": "extract", "bits": bits_spec, "col_major": order == "col", "lsb_bytes": lsb_b, "channel_order": chs},
        })

    # -----------------------------------------------------------------------
    # CAT 02 (15): Trailing EOF Bytes PNG/JPEG & Embedded Magic (021..035)
    # -----------------------------------------------------------------------
    for idx in range(15):
        kind = "jpg" if idx % 3 == 2 else "png"
        slug = f"eof_{kind}_{idx+1:02d}"
        d = next_dir("02_trailing_eof", slug)
        flag = f"flag{{sb200_{cid:03d}_eof_{kind}}}"
        img = make_noise_rgba(48, 48, 2000 + cid).convert("RGB")
        fpath = d / f"challenge.{kind}"
        img.save(fpath)
        payload = (b"\x00DEADBEEF_" + flag.encode() + b"\n") if idx % 2 == 0 else (b"JUNK_HDR" + zlib.compress(flag.encode()))
        with open(fpath, "ab") as f:
            f.write(payload)
        challenges.append({
            "id": cid, "category": "02_trailing_eof", "difficulty": "Easy" if idx % 2 == 0 else "Medium",
            "files": [str(fpath.relative_to(ROOT))], "flag": flag,
            "solver": {"mode": "carve_or_inspect"},
        })

    # -----------------------------------------------------------------------
    # CAT 03 (20): PNG zTXt, Custom Chunks & IDAT Zlib Slack (036..055)
    # -----------------------------------------------------------------------
    for idx in range(20):
        vec = idx % 4
        slug = ["ztxt", "custom_chunk", "idat_slack", "idat_slack_xor"][vec] + f"_{idx+1:02d}"
        d = next_dir("03_png_chunks_idat", slug)
        flag = f"flag{{sb200_{cid:03d}_{slug}}}"
        w, h = 48, 32
        rows = b"".join(bytes([0]) + bytes([(x * 5 + y * 3) & 0xFF for x in range(w * 3)]) for y in range(h))
        ihdr = struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)
        idat_comp = zlib.compress(rows)
        extra = []
        if vec == 0:
            zdata = b"AuthorNote\x00\x00" + zlib.compress(flag.encode())
            extra.append((b"zTXt", zdata))
        elif vec == 1:
            cname = [b"fLaG", b"cTfX", b"sTeG", b"hIdE"][idx % 4]
            extra.append((cname, b"CHUNK:" + flag.encode()))
        elif vec == 2:
            idat_comp = idat_comp + b"SLACK_" + flag.encode()
        else:
            xkey = 0x42 + (idx % 17)
            idat_comp = idat_comp + bytes(b ^ xkey for b in flag.encode())

        raw_png = bytearray(b"\x89PNG\r\n\x1a\n" + png_chunk(b"IHDR", ihdr))
        for k, val in extra:
            raw_png.extend(png_chunk(k, val))
        raw_png.extend(png_chunk(b"IDAT", idat_comp))
        raw_png.extend(png_chunk(b"IEND", b""))
        fpath = d / "challenge.png"
        fpath.write_bytes(bytes(raw_png))
        challenges.append({
            "id": cid, "category": "03_png_chunks_idat", "difficulty": "Hard" if vec >= 2 else "Medium",
            "files": [str(fpath.relative_to(ROOT))], "flag": flag,
            "solver": {"mode": "png_chunks" if vec != 3 else "idat_slack_xor"},
        })

    # -----------------------------------------------------------------------
    # CAT 04 (20): Corrupted PNG IHDR CRC32 Repair (056..075)
    # -----------------------------------------------------------------------
    for idx in range(20):
        mode = idx % 3  # 0: corrupt height, 1: corrupt width, 2: corrupt both W & H
        slug = ["bad_height", "bad_width", "bad_wh"][mode] + f"_{idx+1:02d}"
        d = next_dir("04_png_ihdr_crc", slug)
        flag = f"flag{{sb200_{cid:03d}_{slug}}}"
        w, h = 48 + (idx % 5) * 8, 48 + ((idx * 3) % 7) * 8
        img = make_noise_rgba(w, h, 4000 + cid).convert("RGB")
        # Hide flag inside the LOWER portion of the image in Red LSB 0 (so cropping height hides it!)
        coords = [(x, y) for y in range(h // 2, h) for x in range(w)]
        embed_bits_coords(img, coords, [0], 0, bytes_to_bits(flag.encode() + b"\x00"))
        tmp_png = d / "_orig.png"
        img.save(tmp_png)
        raw = bytearray(tmp_png.read_bytes())
        tmp_png.unlink()
        if mode in (0, 2):
            raw[20:24] = struct.pack(">I", 12)  # wrong height
        if mode in (1, 2):
            raw[16:20] = struct.pack(">I", 16)  # wrong width
        fpath = d / "broken.png"
        fpath.write_bytes(bytes(raw))
        challenges.append({
            "id": cid, "category": "04_png_ihdr_crc", "difficulty": "Hard",
            "files": [str(fpath.relative_to(ROOT))], "flag": flag,
            "solver": {"mode": "repair_png_then_bottom_lsb", "expected_w": w, "expected_h": h},
        })

    # -----------------------------------------------------------------------
    # CAT 05 (15): PNG Scanline Filter Bytes & PLTE Palette Stego (076..090)
    # -----------------------------------------------------------------------
    for idx in range(15):
        use_plte = idx % 2 == 1
        slug = ("plte_lsb" if use_plte else "filter_bytes") + f"_{idx+1:02d}"
        d = next_dir("05_png_filter_plte", slug)
        flag = f"flag{{sb200_{cid:03d}_{slug}}}"
        fpath = d / "challenge.png"
        if not use_plte:
            msg = flag.encode()
            w = 32
            h = len(msg)
            rows = b"".join(bytes([msg[y]]) + bytes([100] * (w * 3)) for y in range(h))
            fpath.write_bytes(build_raw_png(w, h, 2, rows))
        else:
            # Indexed PNG with 256-entry PLTE carrying flag bits in Red LSB!
            bits = bytes_to_bits(flag.encode() + b"\x00")
            palette = bytearray()
            for i in range(256):
                r = ((i * 3) & 0xFE) | (bits[i] if i < len(bits) else 0)
                g = (i * 5) & 0xFF
                b = (i * 7) & 0xFF
                palette.extend([r, g, b])
            w, h = 16, 16
            rows = b"".join(bytes([0]) + bytes([(y * 16 + x) & 0xFF for x in range(w)]) for y in range(h))
            fpath.write_bytes(build_raw_png(w, h, 3, rows, extra_chunks=[(b"PLTE", bytes(palette))]))
        challenges.append({
            "id": cid, "category": "05_png_filter_plte", "difficulty": "Hard",
            "files": [str(fpath.relative_to(ROOT))], "flag": flag,
            "solver": {"mode": "filter_or_plte"},
        })

    # -----------------------------------------------------------------------
    # CAT 06 (20): Geometric Traversals — Hilbert, Spiral, ZigZag, RGB Parity (091..110)
    # -----------------------------------------------------------------------
    travs = ["hilbert", "spiral", "zigzag", "rgb_parity"]
    for idx in range(20):
        tv = travs[idx % 4]
        slug = f"{tv}_{idx+1:02d}"
        d = next_dir("06_non_linear_traversals", slug)
        flag = f"flag{{sb200_{cid:03d}_{tv}}}"
        w, h = 64, 64
        img = make_noise_rgba(w, h, 6000 + cid)
        bits = bytes_to_bits(flag.encode() + b"\x00")
        if tv == "hilbert":
            coords = [h2xy(64, i) for i in range(64 * 64)]
            embed_bits_coords(img, coords, [0], 0, bits)
        elif tv == "spiral":
            coords = spiral_coords(w, h)
            embed_bits_coords(img, coords, [0, 1, 2], 0, bits)
        elif tv == "zigzag":
            coords = zigzag_coords(w, h)
            embed_bits_coords(img, coords, [0, 1, 2], 0, bits)
        else:
            px = img.load()
            bi = 0
            for y in range(h):
                for x in range(w):
                    if bi >= len(bits):
                        break
                    r, g, b, a = px[x, y]
                    cur_par = (r ^ g ^ b) & 1
                    if cur_par != bits[bi]:
                        b ^= 1
                    px[x, y] = (r, g, b, a)
                    bi += 1
        fpath = d / "challenge.png"
        img.save(fpath)
        challenges.append({
            "id": cid, "category": "06_non_linear_traversals", "difficulty": "Hard",
            "files": [str(fpath.relative_to(ROOT))], "flag": flag,
            "solver": {"mode": "traversal", "traversal": tv},
        })

    # -----------------------------------------------------------------------
    # CAT 07 (20): CPython MT19937 PRNG Shuffle + XOR (111..130)
    # -----------------------------------------------------------------------
    for idx in range(20):
        seed = 1337 + idx * 313
        xkey = 0 if idx < 8 else (0x15 + idx * 7) & 0xFF
        slug = f"mt19937_s{seed}_x{xkey:02x}"
        d = next_dir("07_prng_mt19937_xor", slug)
        flag = f"flag{{sb200_{cid:03d}_mt_{seed}}}"
        w, h = 64, 64
        img = make_noise_rgba(w, h, 7000 + cid)
        coords = [(x, y) for y in range(h) for x in range(w)]
        prng = random.Random(seed)
        prng.shuffle(coords)
        raw_payload = bytes(b ^ xkey for b in (flag.encode() + b"\x00\x00\x00"))
        embed_bits_coords(img, coords, [2], 0, bytes_to_bits(raw_payload))
        fpath = d / "challenge.png"
        img.save(fpath)
        challenges.append({
            "id": cid, "category": "07_prng_mt19937_xor", "difficulty": "Hard",
            "files": [str(fpath.relative_to(ROOT))], "flag": flag,
            "solver": {"mode": "mt19937", "seed": seed, "bits": "b0", "xor_key": xkey},
        })

    # -----------------------------------------------------------------------
    # CAT 08 (15): Dual-Image Combiners (XOR, AbsDiff, Add, Sub, Amp) (131..145)
    # -----------------------------------------------------------------------
    ops = ["xor", "absdiff", "sub", "add", "xor"]
    for idx in range(15):
        op = ops[idx % len(ops)]
        slug = f"combine_{op}_{idx+1:02d}"
        d = next_dir("08_dual_image_combine", slug)
        flag = f"flag{{sb200_{cid:03d}_{op}}}"
        w, h = 64, 32
        img_a = make_noise_rgba(w, h, 8000 + cid)
        img_b = Image.new("RGBA", (w, h))
        apx, bpx = img_a.load(), img_b.load()
        bits = bytes_to_bits(flag.encode() + b"\x00\x00")
        bi = 0
        for y in range(h):
            for x in range(w):
                ra, ga, ba, aa = apx[x, y]
                want_r_lsb = bits[bi] if bi < len(bits) else 0
                bi += 1
                # Construct B pixel so combine(A, B, op).R has bit 0 == want_r_lsb
                if op == "xor":
                    rb = (ra ^ want_r_lsb) & 0xFF
                elif op == "absdiff":
                    rb = (ra ^ 1) if want_r_lsb == 1 else ra
                elif op == "sub":
                    rb = (ra - want_r_lsb) & 0xFF
                else:  # add -> (ra + rb) & 1 == want_r_lsb
                    rb = (want_r_lsb - ra) & 0xFF
                bpx[x, y] = (rb, ga, ba, 255)
        fa, fb = d / "share_a.png", d / "share_b.png"
        img_a.save(fa)
        img_b.save(fb)
        challenges.append({
            "id": cid, "category": "08_dual_image_combine", "difficulty": "Medium",
            "files": [str(fa.relative_to(ROOT)), str(fb.relative_to(ROOT))], "flag": flag,
            "solver": {"mode": "combine_then_extract", "op": op, "bits": "r0"},
        })

    # -----------------------------------------------------------------------
    # CAT 09 (15): Animated GIF Multi-Frame Combiner & Delay Timing (146..160)
    # -----------------------------------------------------------------------
    for idx in range(15):
        use_delays = idx % 2 == 0
        slug = ("gif_delays" if use_delays else "gif_multiframe_or") + f"_{idx+1:02d}"
        d = next_dir("09_animated_gif", slug)
        flag = f"flag{{sb200_{cid:03d}_gif}}"
        fpath = d / "challenge.gif"
        if use_delays:
            bits = bytes_to_bits(flag.encode())
            durations = [50 if b == 0 else 110 for b in bits]
            frames = [Image.new("RGB", (8, 8), ((i * 7) & 0xFF, 40, 120)) for i in range(len(durations))]
            frames[0].save(fpath, save_all=True, append_images=frames[1:], duration=durations, loop=0)
        else:
            # Split Red LSB 0 bits across 4 GIF frames via OR!
            w, h = 64, 32
            bits = bytes_to_bits(flag.encode() + b"\x00")
            frames = [Image.new("RGB", (w, h), (0, 20, 40)) for _ in range(4)]
            fpx = [f.load() for f in frames]
            for bi, bit in enumerate(bits):
                if bit == 1:
                    x, y = bi % w, bi // w
                    fi = bi % 4
                    r, g, b = fpx[fi][x, y]
                    fpx[fi][x, y] = (r | 1, g, b)
            frames[0].save(fpath, save_all=True, append_images=frames[1:], duration=60, loop=0)
        challenges.append({
            "id": cid, "category": "09_animated_gif", "difficulty": "Hard",
            "files": [str(fpath.relative_to(ROOT))], "flag": flag,
            "solver": {"mode": "gif_delays" if use_delays else "gif_frames_or"},
        })

    # -----------------------------------------------------------------------
    # CAT 10 (15): WAV PCM LSB & Zlib-Compressed Audio Payloads (161..175)
    # -----------------------------------------------------------------------
    for idx in range(15):
        use_zlib = idx % 3 == 2
        bps = 2 if idx % 2 == 1 else 1
        slug = ("wav_lsb_zlib" if use_zlib else f"wav_lsb_{bps}b") + f"_{idx+1:02d}"
        d = next_dir("10_wav_pcm_lsb", slug)
        flag = f"flag{{sb200_{cid:03d}_wavlsb}}"
        payload = zlib.compress(flag.encode()) if use_zlib else (flag.encode() + b"\x00\x00")
        bits = bytes_to_bits(payload)
        samples = []
        sr = 8000
        need_samples = (len(bits) + bps - 1) // bps + 200
        bi = 0
        for i in range(need_samples):
            val = int(12000 * math.sin(2 * math.pi * 440.0 * i / sr))
            mask = ~((1 << bps) - 1)
            val &= mask
            for b in range(bps):
                if bi < len(bits):
                    val |= (bits[bi] << b)
                    bi += 1
            samples.append(max(-32768, min(32767, val)))
        fpath = d / "challenge.wav"
        write_wav_samples(fpath, samples, channels=1, sr=sr)
        challenges.append({
            "id": cid, "category": "10_wav_pcm_lsb", "difficulty": "Hard" if use_zlib else "Medium",
            "files": [str(fpath.relative_to(ROOT))], "flag": flag,
            "solver": {"mode": "wav_lsb", "lsb_bits": bps, "zlib": use_zlib},
        })

    # -----------------------------------------------------------------------
    # CAT 11 (15): WAV DTMF & Morse Code (Incl. Stereo L-R Cancellation) (176..190)
    # -----------------------------------------------------------------------
    for idx in range(15):
        is_morse = idx % 2 == 1
        stereo_lr = idx % 3 == 0
        sr = 8000
        if not is_morse:
            code = f"{1000 + cid:04d}#{70 + idx:02d}"
            slug = ("dtmf_lr" if stereo_lr else "dtmf_mono") + f"_{idx+1:02d}"
            d = next_dir("11_wav_dtmf_morse", slug)
            flag = f"flag{{sb200_dtmf_{code}}}"
            samples = []
            for ch in code:
                fl, fh = DTMF_MAP[ch]
                for i in range(640):
                    v = int(11000 * (math.sin(2 * math.pi * fl * i / sr) + math.sin(2 * math.pi * fh * i / sr)))
                    if stereo_lr:
                        samples.extend([v, -v])
                    else:
                        samples.append(v)
                samples.extend([0] * (1200 if stereo_lr else 600))
            fpath = d / "challenge.wav"
            write_wav_samples(fpath, samples, channels=2 if stereo_lr else 1, sr=sr)
            challenges.append({
                "id": cid, "category": "11_wav_dtmf_morse", "difficulty": "Hard" if stereo_lr else "Medium",
                "files": [str(fpath.relative_to(ROOT))], "flag": flag, "raw_signal": code,
                "solver": {"mode": "wav_dtmf"},
            })
        else:
            word = f"SB{cid:03d}OK"
            slug = ("morse_lr" if stereo_lr else "morse_mono") + f"_{idx+1:02d}"
            d = next_dir("11_wav_dtmf_morse", slug)
            flag = f"flag{{sb200_morse_{word}}}"
            dot = 400
            samples = []
            def emit(on: bool, units: int):
                for i in range(dot * units):
                    v = int(16000 * math.sin(2 * math.pi * 800.0 * i / sr)) if on else 0
                    if stereo_lr:
                        samples.extend([v, -v])
                    else:
                        samples.append(v)
            for li, ch in enumerate(word):
                if li > 0:
                    emit(False, 3)
                m = MORSE_MAP[ch]
                for si, sym in enumerate(m):
                    if si > 0:
                        emit(False, 1)
                    emit(True, 3 if sym == "-" else 1)
            fpath = d / "challenge.wav"
            write_wav_samples(fpath, samples, channels=2 if stereo_lr else 1, sr=sr)
            challenges.append({
                "id": cid, "category": "11_wav_dtmf_morse", "difficulty": "Hard" if stereo_lr else "Medium",
                "files": [str(fpath.relative_to(ROOT))], "flag": flag, "raw_signal": word,
                "solver": {"mode": "wav_morse"},
            })

    # -----------------------------------------------------------------------
    # CAT 12 (10): Insane Multi-Layer Chained CTF Puzzles (191..200)
    # Broken PNG IHDR CRC + CPython MT19937 Shuffled Bottom-Half + Zlib + XOR!
    # -----------------------------------------------------------------------
    for idx in range(10):
        seed = 9001 + idx * 111
        xkey = 0x55 + idx * 9
        slug = f"insane_chain_{idx+1:02d}"
        d = next_dir("12_multi_layer_insane", slug)
        flag = f"flag{{sb200_insane_{cid:03d}}}"
        w, h = 64, 64
        img = make_noise_rgba(w, h, 9500 + cid).convert("RGB")
        # Layer 1: Zlib compress + XOR encrypt the flag!
        cipher = bytes(b ^ xkey for b in zlib.compress(flag.encode()))
        # Length header isn't needed if zlib ignores trailing? Actually keep XOR key cleanly or trailing null/tag:
        # Wrap with recognizable marker after XOR so XOR-bruteforce finds zlib header? Better: XOR INSIDE zlib -> no, XOR plain or zlib!
        # Plain ASCII marker + flag -> XOR xkey -> MT19937 scatter -> save PNG -> corrupt IHDR height!
        payload = b"CHAIN_START:" + flag.encode() + b"\x00\x00"
        cipher_msg = bytes(b ^ xkey for b in payload)
        coords = [(x, y) for y in range(h) for x in range(w)]
        random.Random(seed).shuffle(coords)
        embed_bits_coords(img, coords, [0], 0, bytes_to_bits(cipher_msg))
        tmp_png = d / "_full.png"
        img.save(tmp_png)
        raw = bytearray(tmp_png.read_bytes())
        tmp_png.unlink()
        raw[20:24] = struct.pack(">I", 10)  # break height 64 -> 10 without fixing CRC
        fpath = d / "challenge_broken.png"
        fpath.write_bytes(bytes(raw))
        challenges.append({
            "id": cid, "category": "12_multi_layer_insane", "difficulty": "Insane",
            "files": [str(fpath.relative_to(ROOT))], "flag": flag,
            "solver": {"mode": "insane_chain", "seed": seed, "bits": "r0", "xor_key": xkey},
        })

    assert len(challenges) == 200, f"Expected 200 challenges, got {len(challenges)}"
    MANIFEST_PATH.write_text(json.dumps({"total": 200, "challenges": challenges}, indent=2), encoding="utf-8")
    print(f"[+] Successfully generated {len(challenges)} CTF steganography challenges in {CHAL_ROOT}")


if __name__ == "__main__":
    generate_all()
