import json
import os
import random
import shutil
import struct
import zlib
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
HARD_ROOT = ROOT / "hard_100"
MANIFEST_PATH = ROOT / "hard_100_manifest.json"


def png_chunk(kind: bytes, data: bytes) -> bytes:
    return (
        struct.pack(">I", len(data))
        + kind
        + data
        + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)
    )


def bytes_to_bits(data: bytes):
    bits = []
    for b in data:
        for i in range(7, -1, -1):
            bits.append((b >> i) & 1)
    return bits


def make_noise_rgb(w: int, h: int, seed: int) -> Image.Image:
    r = random.Random(seed)
    img = Image.new("RGB", (w, h))
    px = img.load()
    for y in range(h):
        for x in range(w):
            px[x, y] = (r.randint(25, 225), r.randint(25, 225), r.randint(25, 225))
    return img


def generate_hard_100():
    if HARD_ROOT.exists():
        shutil.rmtree(HARD_ROOT)
    HARD_ROOT.mkdir(parents=True, exist_ok=True)

    challenges = []
    cid = 200

    def next_dir(cat: str, slug: str) -> Path:
        nonlocal cid
        cid += 1
        d = HARD_ROOT / cat / f"{cid:03d}_{slug}"
        d.mkdir(parents=True, exist_ok=True)
        return d

    # -----------------------------------------------------------------------
    # CAT 13 (15): Shuffled PNG IDAT Chunks + Hidden Payloads (201..215)
    # -----------------------------------------------------------------------
    for idx in range(15):
        n_chunks = 4 + (idx % 4)  # 4..7 IDAT chunks
        d = next_dir("13_shuffled_idat", f"idat_perm_{n_chunks}chunks_{idx+1:02d}")
        flag = f"flag{{sb300_{cid:03d}_idat_reordered}}"
        w, h = 48, 32
        img = make_noise_rgb(w, h, 13000 + cid)
        px = img.load()
        bits = bytes_to_bits(flag.encode() + b"\x00\x00")
        for bi, bit in enumerate(bits):
            x, y = bi % w, bi // w
            r, g, b = px[x, y]
            px[x, y] = ((r & ~1) | bit, g, b)

        rows = bytearray()
        for y in range(h):
            rows.append(0)
            for x in range(w):
                rows.extend(px[x, y])
        comp = zlib.compress(bytes(rows))
        step = max(1, len(comp) // n_chunks)
        parts = [comp[i * step : (i + 1) * step] for i in range(n_chunks - 1)] + [comp[(n_chunks - 1) * step :]]

        # Deterministic non-identity permutation
        perm = list(range(n_chunks))
        random.Random(300 + idx).shuffle(perm)
        if perm == list(range(n_chunks)):
            perm = list(reversed(perm))

        ihdr = struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)
        raw_png = bytearray(b"\x89PNG\r\n\x1a\n" + png_chunk(b"IHDR", ihdr))
        for p_idx in perm:
            raw_png.extend(png_chunk(b"IDAT", parts[p_idx]))
        raw_png.extend(png_chunk(b"IEND", b""))

        fpath = d / "shuffled.png"
        fpath.write_bytes(bytes(raw_png))
        challenges.append({
            "id": cid, "category": "13_shuffled_idat", "difficulty": "Hard",
            "files": [str(fpath.relative_to(ROOT))], "flag": flag,
        })

    # -----------------------------------------------------------------------
    # CAT 14 (15): Swapped / Camouflaged PLTE Palettes (color_type=3) (216..230)
    # -----------------------------------------------------------------------
    for idx in range(15):
        use_all_black = idx % 2 == 0
        slug = ("plte_allblack" if use_all_black else "plte_shuffled") + f"_{idx+1:02d}"
        d = next_dir("14_swapped_palette", slug)
        flag = f"flag{{sb300_{cid:03d}_plte_index}}"
        w, h = 64, 16
        bits = bytes_to_bits(flag.encode() + b"\x00\x00")
        rows = bytearray()
        bi = 0
        r_rng = random.Random(14000 + cid)
        for y in range(h):
            rows.append(0)
            for x in range(w):
                bit = bits[bi] if bi < len(bits) else 0
                bi += 1
                # High bits hold noisy palette indices so gray map looks textured, LSB holds true flag!
                base_idx = r_rng.randrange(0, 254, 2)
                rows.append(base_idx | bit)

        if use_all_black:
            plte = bytes([0] * 768)
        else:
            # Totally random palette colors defeating standard visual inspection & RGB LSB!
            plte = bytes(r_rng.randint(0, 255) for _ in range(768))

        ihdr = struct.pack(">IIBBBBB", w, h, 8, 3, 0, 0, 0)
        raw_png = (
            b"\x89PNG\r\n\x1a\n"
            + png_chunk(b"IHDR", ihdr)
            + png_chunk(b"PLTE", plte)
            + png_chunk(b"IDAT", zlib.compress(bytes(rows)))
            + png_chunk(b"IEND", b"")
        )
        fpath = d / "camo_palette.png"
        fpath.write_bytes(raw_png)
        challenges.append({
            "id": cid, "category": "14_swapped_palette", "difficulty": "Hard",
            "files": [str(fpath.relative_to(ROOT))], "flag": flag,
        })

    # -----------------------------------------------------------------------
    # CAT 15 (15): JPEG COM / APPn / DQT Quantization LSB & Post-EOI (231..245)
    # -----------------------------------------------------------------------
    for idx in range(15):
        mode = idx % 3  # 0: DQT table LSB, 1: COM marker, 2: post-EOI zlib
        slug = ["jpg_dqt_lsb", "jpg_com", "jpg_eoi_zlib"][mode] + f"_{idx+1:02d}"
        d = next_dir("15_jpeg_forensics", slug)
        flag = f"flag{{sb300_{cid:03d}_jpeg}}"
        # Construct valid minimal JPEG baseline image via Pillow first
        base_img = make_noise_rgb(32, 32, 15000 + cid)
        tmp_jpg = d / "_base.jpg"
        base_img.save(tmp_jpg, format="JPEG", quality=85)
        raw_jpg = bytearray(tmp_jpg.read_bytes())
        tmp_jpg.unlink()

        if mode == 0:
            # Inject custom DQT quantization table(s) whose LSBs hold the flag bits!
            flag_bits = bytes_to_bits(flag.encode() + b"\x00")
            # Need multiple of 64 entries (256 entries = 4 tables of 64 bytes -> 32 bytes capacity)
            dqt_payload = bytearray()
            for tbl_id in range(4):
                dqt_payload.append(tbl_id)  # 8-bit prec, id=tbl_id
                for k in range(64):
                    bit_idx = tbl_id * 64 + k
                    bit = flag_bits[bit_idx] if bit_idx < len(flag_bits) else 0
                    dqt_payload.append((16 & ~1) | bit)
            seg = b"\xFF\xDB" + struct.pack(">H", len(dqt_payload) + 2) + bytes(dqt_payload)
            raw_jpg = bytearray(raw_jpg[:2] + seg + raw_jpg[2:])
        elif mode == 1:
            com = b"METADATA:" + flag.encode()
            seg = b"\xFF\xFE" + struct.pack(">H", len(com) + 2) + com
            raw_jpg = bytearray(raw_jpg[:2] + seg + raw_jpg[2:])
        else:
            raw_jpg.extend(b"EOI_HIDDEN" + zlib.compress(flag.encode()))

        fpath = d / "challenge.jpg"
        fpath.write_bytes(bytes(raw_jpg))
        challenges.append({
            "id": cid, "category": "15_jpeg_forensics", "difficulty": "Hard",
            "files": [str(fpath.relative_to(ROOT))], "flag": flag,
        })

    # -----------------------------------------------------------------------
    # CAT 16 (15): CPython random.getrandbits(8) PRNG XOR Streams (246..260)
    # -----------------------------------------------------------------------
    for idx in range(15):
        seed = 5000 + idx * 7919  # up to ~115,000
        embed_in_png = idx % 2 == 1
        slug = ("prng_xor_lsb" if embed_in_png else "prng_xor_bin") + f"_s{seed}"
        d = next_dir("16_prng_xor_stream", slug)
        flag = f"flag{{sb300_{cid:03d}_prng}}"
        prng = random.Random(seed)
        cipher = bytes(b ^ prng.getrandbits(8) for b in flag.encode())
        if not embed_in_png:
            fpath = d / "payload.bin"
            fpath.write_bytes(cipher)
        else:
            # Embed PRNG-XOR encrypted payload into Red bit 0 LSBs of a PNG!
            w, h = 48, 32
            img = make_noise_rgb(w, h, 16000 + cid)
            px = img.load()
            bits = bytes_to_bits(cipher)
            for bi, bit in enumerate(bits):
                x, y = bi % w, bi // w
                r, g, b = px[x, y]
                px[x, y] = ((r & ~1) | bit, g, b)
            fpath = d / "challenge.png"
            img.save(fpath)
        challenges.append({
            "id": cid, "category": "16_prng_xor_stream", "difficulty": "Insane",
            "files": [str(fpath.relative_to(ROOT))], "flag": flag,
        })

    # -----------------------------------------------------------------------
    # CAT 17 (10): Wu-Tsai Pixel Value Differencing (PVD) (261..270)
    # -----------------------------------------------------------------------
    for idx in range(10):
        d = next_dir("17_wu_tsai_pvd", f"pvd_{idx+1:02d}")
        flag = f"flag{{sb300_{cid:03d}_pvd}}"
        bits = bytes_to_bits(flag.encode() + b"\x00\x00")
        w, h = 64, 32
        img = Image.new("RGB", (w, h), (120, 130, 140))
        px = img.load()
        bi = 0
        # Use [0..7] range (3 bits per pixel pair) with subtle spatial base variation
        r_rng = random.Random(17000 + cid)
        for y in range(h):
            for x in range(0, w, 2):
                p0 = r_rng.randint(80, 180)
                val3 = 0
                for _ in range(3):
                    bit = bits[bi] if bi < len(bits) else 0
                    bi += 1
                    val3 = (val3 << 1) | bit
                p1 = p0 + val3  # |p0 - p1| == val3 in [0..7] -> extracts val3 directly!
                px[x, y] = (p0, r_rng.randint(50, 200), r_rng.randint(50, 200))
                px[x + 1, y] = (p1, r_rng.randint(50, 200), r_rng.randint(50, 200))
        fpath = d / "challenge.png"
        img.save(fpath)
        challenges.append({
            "id": cid, "category": "17_wu_tsai_pvd", "difficulty": "Hard",
            "files": [str(fpath.relative_to(ROOT))], "flag": flag,
        })

    # -----------------------------------------------------------------------
    # CAT 18 (15): Unicode Zero-Width & SNOW Whitespace Stego (271..285)
    # -----------------------------------------------------------------------
    for idx in range(15):
        use_snow = idx % 3 == 2
        embed_in_png = idx % 3 == 1
        slug = ("snow_ws" if use_snow else ("zwsp_png_eof" if embed_in_png else "zwsp_text")) + f"_{idx+1:02d}"
        d = next_dir("18_unicode_snow_text", slug)
        flag = f"flag{{sb300_{cid:03d}_{'snow' if use_snow else 'zwsp'}}}"
        bits = bytes_to_bits(flag.encode())

        if use_snow:
            # Hide 4 bits per line as trailing ' ' (0) / '\t' (1)
            lines = []
            for i in range(0, len(bits), 4):
                chunk = bits[i : i + 4]
                tail = "".join(" " if b == 0 else "\t" for b in chunk)
                lines.append(f"Normal log line #{i//4:02d}: OK{tail}")
            fpath = d / "notes.txt"
            fpath.write_text("\n".join(lines) + "\n", encoding="utf-8")
        elif embed_in_png:
            img = make_noise_rgb(32, 32, 18000 + cid)
            fpath = d / "challenge.png"
            img.save(fpath)
            zw = "".join("\u200b" if b == 0 else "\u200c" for b in bits)
            with open(fpath, "ab") as f:
                f.write(("README: completely harmless comment " + zw + "\n").encode("utf-8"))
        else:
            zw = "".join("\u200b" if b == 0 else "\u200c" for b in bits)
            fpath = d / "document.txt"
            fpath.write_text(f"Confidential memo header.{zw} Nothing unusual to see here.\n", encoding="utf-8")

        challenges.append({
            "id": cid, "category": "18_unicode_snow_text", "difficulty": "Hard",
            "files": [str(fpath.relative_to(ROOT))], "flag": flag,
        })

    # -----------------------------------------------------------------------
    # CAT 19 (15): Triple-Layer Ultimate Nightmares (286..300)
    # Broken IHDR CRC + 4 Shuffled IDATs + Unknown MT19937 Seed + Single-Byte XOR!
    # -----------------------------------------------------------------------
    for idx in range(15):
        seed = 3100 + idx * 541
        xkey = 0x33 + idx * 11
        d = next_dir("19_ultimate_nightmares", f"nightmare_{idx+1:02d}")
        flag = f"flag{{sb300_ult_{cid:03d}}}"
        w, h = 64, 64
        img = make_noise_rgb(w, h, 19000 + cid)
        px = img.load()
        cipher = bytes(b ^ xkey for b in (flag.encode() + b"\x00\x00"))
        bits = bytes_to_bits(cipher)
        coords = [(x, y) for y in range(h) for x in range(w)]
        random.Random(seed).shuffle(coords)
        for bi, bit in enumerate(bits):
            x, y = coords[bi]
            r, g, b = px[x, y]
            px[x, y] = ((r & ~1) | bit, g, b)

        rows = bytearray()
        for y in range(h):
            rows.append(0)
            for x in range(w):
                rows.extend(px[x, y])
        comp = zlib.compress(bytes(rows))
        step = max(1, len(comp) // 4)
        parts = [comp[0:step], comp[step : 2 * step], comp[2 * step : 3 * step], comp[3 * step :]]
        perm = [2, 0, 3, 1]
        ihdr = struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)
        raw_png = bytearray(b"\x89PNG\r\n\x1a\n" + png_chunk(b"IHDR", ihdr))
        for p_idx in perm:
            raw_png.extend(png_chunk(b"IDAT", parts[p_idx]))
        raw_png.extend(png_chunk(b"IEND", b""))
        # Break height 64 -> 14 WITHOUT updating IHDR CRC!
        raw_png[20:24] = struct.pack(">I", 14)

        fpath = d / "nightmare.png"
        fpath.write_bytes(bytes(raw_png))
        challenges.append({
            "id": cid, "category": "19_ultimate_nightmares", "difficulty": "Ultimate",
            "files": [str(fpath.relative_to(ROOT))], "flag": flag,
        })

    assert len(challenges) == 100, f"Expected 100 hard challenges, got {len(challenges)}"
    MANIFEST_PATH.write_text(json.dumps({"total": 100, "challenges": challenges}, indent=2), encoding="utf-8")
    print(f"[+] Successfully generated 100 Hard/Ultimate challenges (#201..#300) in {HARD_ROOT}")


if __name__ == "__main__":
    generate_hard_100()
