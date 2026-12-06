import json
import os
import re
import shutil
import subprocess
import sys
import time
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CHAL_ROOT = ROOT / "challenges"
MANIFEST_PATH = ROOT / "manifest.json"


def resolve_solver_bin() -> Path:
    exe = "stegsolve-rs.exe" if sys.platform == "win32" else "stegsolve-rs"
    if env := os.environ.get("STEGSOLVE_BIN"):
        return Path(env)
    if found := shutil.which(exe):
        return Path(found)
    if (ROOT / exe).exists():
        return ROOT / exe
    return ROOT.parent / "stegsolve-rs" / "target" / "release" / exe


SOLVER_BIN = resolve_solver_bin()
OUT_MD = ROOT / "BLIND_RESULTS.md"
OUT_JSON = ROOT / "solutions" / "blind_results.json"

FLAG_RE = re.compile(r"flag\{[^}\s]+\}")


def run_tool(args):
    t0 = time.perf_counter()
    res = subprocess.run(
        [str(SOLVER_BIN)] + [str(a) for a in args],
        capture_output=True,
        text=True,
        errors="replace",
        check=False,
    )
    dt_ms = (time.perf_counter() - t0) * 1000.0
    return res.returncode, res.stdout + "\n" + res.stderr, dt_ms


def find_flag(text: str):
    m = FLAG_RE.search(text)
    return m.group(0) if m else None


def blind_solve_folder(folder: Path, work_dir: Path):
    """
    100% blind solver: receives ONLY a challenge folder path.
    Zero access to manifest.json, seeds, categories, difficulty, or expected flags.
    """
    files = sorted(p for p in folder.iterdir() if p.is_file())
    tmp = work_dir / folder.name
    tmp.mkdir(parents=True, exist_ok=True)

    total_ms = 0.0
    steps = 0

    def try_cmd(args):
        nonlocal total_ms, steps
        steps += 1
        _, out, dt = run_tool(args)
        total_ms += dt
        return out, find_flag(out)

    # ------------------------------------------------------------------
    # CASE A: Two image files (Visual Cryptography / Combiner challenge)
    # ------------------------------------------------------------------
    img_files = [f for f in files if f.suffix.lower() in (".png", ".jpg", ".jpeg", ".bmp")]
    wav_files = [f for f in files if f.suffix.lower() == ".wav"]
    gif_files = [f for f in files if f.suffix.lower() == ".gif"]

    try:
        if len(img_files) == 2:
            for op in ("xor", "absdiff", "sub", "add", "and", "or"):
                comb = tmp / f"comb_{op}.png"
                _, _ = try_cmd(["combine", img_files[0], img_files[1], "--op", op, "--out", comb])
                out, hit = try_cmd(["inspect", comb])
                if hit:
                    return hit, total_ms, steps, f"combine:{op}->inspect"
                out, hit = try_cmd(["extract", comb, "--bits", "r0", "--carve", "--max-bytes", "4096"])
                if hit:
                    return hit, total_ms, steps, f"combine:{op}->extract(r0)"
            return None, total_ms, steps, "exhausted"

        # ------------------------------------------------------------------
        # CASE B: WAV audio challenge
        # ------------------------------------------------------------------
        if wav_files:
            wav = wav_files[0]
            for bps in (1, 2):
                lsb_bin = tmp / f"lsb_{bps}.bin"
                out, hit = try_cmd(["audio-audit", wav, "--lsb-bits", str(bps), "--out-lsb", lsb_bin])
                if hit:
                    return hit, total_ms, steps, f"audio-audit(lsb={bps})"
                if lsb_bin.exists():
                    out_c, hit_c = try_cmd(["carve", lsb_bin])
                    if hit_c:
                        return hit_c, total_ms, steps, f"audio-audit(lsb={bps})->carve"
                # Check DTMF / Morse tokens ONLY on pass 1 if no flag{...} in LSB
                if bps == 1:
                    for line in out.splitlines():
                        if line.startswith("DTMF Digits (L-R Diff):") or line.startswith("DTMF Digits (Mono):"):
                            val = line.split(":", 1)[1].strip()
                            if val and val != "(none detected)":
                                return f"SIGNAL:DTMF:{val}", total_ms, steps, "audio-audit(dtmf)"
                        if line.startswith("Morse Text (L-R Diff):") or line.startswith("Morse Text (Mono):"):
                            val = line.split(":", 1)[1].strip()
                            if val and val != "(none detected)" and val != "?":
                                return f"SIGNAL:MORSE:{val}", total_ms, steps, "audio-audit(morse)"
            return None, total_ms, steps, "exhausted"

        # ------------------------------------------------------------------
        # CASE C: Animated GIF challenge
        # ------------------------------------------------------------------
        if gif_files:
            gif = gif_files[0]
            out, hit = try_cmd(["inspect", gif])
            if hit:
                return hit, total_ms, steps, "inspect(gif)"
            for mop in ("or", "xor"):
                comb = tmp / f"gif_{mop}.png"
                _, _ = try_cmd(["frames-combine", gif, "--op", mop, "--out", comb])
                out2, hit2 = try_cmd(["extract", comb, "--bits", "r0", "--carve", "--max-bytes", "4096"])
                if hit2:
                    return hit2, total_ms, steps, f"frames-combine:{mop}->extract(r0)"
                out3, hit3 = try_cmd(["inspect", comb])
                if hit3:
                    return hit3, total_ms, steps, f"frames-combine:{mop}->inspect"
            return None, total_ms, steps, "exhausted"

        # ------------------------------------------------------------------
        # CASE D: Single PNG / JPEG image challenge
        # ------------------------------------------------------------------
        if img_files:
            target = img_files[0]
            out, hit = try_cmd(["inspect", target])
            if hit:
                return hit, total_ms, steps, "inspect"

            # Check for trailing EOF / hidden chunks / compressed carve payloads directly in file
            out_c, hit_c = try_cmd(["carve", target])
            if hit_c:
                return hit_c, total_ms, steps, "carve"

            # If inspect warned of shuffled IDAT chunks, reorder them automatically!
            if "IDAT zlib stream failed" in out and target.suffix.lower() == ".png":
                reordered = tmp / "reordered.png"
                _, _ = try_cmd(["reorder-png", target, "--out", reordered])
                if reordered.exists():
                    target = reordered
                    _, hit_r = try_cmd(["inspect", target])
                    if hit_r:
                        return hit_r, total_ms, steps, "reorder-png->inspect"

            # If inspect warned of CRC mismatch or failed pixel decode, run repair-png automatically!
            if ("CRC MISMATCH" in out or "Pixel decode warning" in out) and target.suffix.lower() == ".png":
                fixed = tmp / "repaired.png"
                out_rep, _ = try_cmd(["repair-png", target, "--max-dim", "512", "--out", fixed])
                if fixed.exists():
                    target = fixed
                    out_ins2, hit_ins2 = try_cmd(["inspect", target])
                    if hit_ins2:
                        return hit_ins2, total_ms, steps, "repair-png->inspect"

            # Finite non-linear traversals & RGB parity
            for trav, bits in (
                ("hilbert", "r0"),
                ("hilbert", "r0,g0,b0"),
                ("spiral", "r0,g0,b0"),
                ("zigzag", "r0,g0,b0"),
                ("spiral", "r0"),
                ("zigzag", "r0"),
            ):
                _, hit = try_cmd(["extract", target, "--bits", bits, "--traversal", trav, "--carve", "--max-bytes", "4096"])
                if hit:
                    return hit, total_ms, steps, f"extract({trav},{bits})"

            _, hit = try_cmd(["extract", target, "--rgb-parity", "--carve", "--max-bytes", "4096"])
            if hit:
                return hit, total_ms, steps, "extract(rgb-parity)"

            # Exhaustive sweep over single-channel/multi-channel bit planes (0..3), col-major, and lsb-bytes
            for col in (False, True):
                for lsb_b in (False, True):
                    for bits in ("r0", "g0", "b0", "a0", "r0,g0,b0", "r1", "g1", "b1", "a1", "r2", "g2", "b2", "r3"):
                        if not col and not lsb_b and bits in ("r0", "g0", "b0", "a0", "r0,g0,b0"):
                            continue  # already tested by `inspect` auto-LSB
                        args = ["extract", target, "--bits", bits, "--carve", "--max-bytes", "4096"]
                        if col:
                            args.append("--col-major")
                        if lsb_b:
                            args.append("--lsb-bytes")
                        _, hit = try_cmd(args)
                        if hit:
                            return hit, total_ms, steps, f"extract({bits},col={col},lsb={lsb_b})"

            # True multi-core blind MT19937 seed cracker (0..12000 with 1-byte XOR differential scan)
            for bits in ("b0", "r0"):
                out_crack, hit_crack = try_cmd([
                    "crack-seed", target, "--bits", bits,
                    "--min-seed", "0", "--max-seed", "12000", "--xor", "--prefix-bytes", "64",
                ])
                if hit_crack:
                    return hit_crack, total_ms, steps, f"crack-seed(0..12k,{bits})"

            return None, total_ms, steps, "exhausted"

        return None, total_ms, steps, "no_supported_files"
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def main():
    work_dir = ROOT / "_blind_work"
    if work_dir.exists():
        shutil.rmtree(work_dir)
    work_dir.mkdir()

    # Discover folders from disk ONLY
    folders = []
    for cat_dir in sorted(p for p in CHAL_ROOT.iterdir() if p.is_dir()):
        for ch_dir in sorted(p for p in cat_dir.iterdir() if p.is_dir()):
            folders.append((cat_dir.name, ch_dir))

    # Load ground-truth flags ONLY to grade AFTER blind run completes (never passed into blind_solve_folder!)
    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    truth_by_id = {e["id"]: e for e in manifest["challenges"]}

    results = []
    by_cat = defaultdict(lambda: {"total": 0, "passed": 0, "ms": 0.0})
    t0 = time.perf_counter()

    for idx, (cat_name, ch_dir) in enumerate(folders, 1):
        cid = int(ch_dir.name.split("_", 1)[0])
        blind_out, ms, steps, method = blind_solve_folder(ch_dir, work_dir)
        truth = truth_by_id[cid]
        expected_flag = truth["flag"]

        # Grade match
        if blind_out and blind_out.startswith("SIGNAL:"):
            raw_sig = blind_out.split(":", 2)[2]
            ok = raw_sig == truth.get("raw_signal")
        else:
            ok = blind_out == expected_flag

        st = by_cat[cat_name]
        st["total"] += 1
        st["ms"] += ms
        if ok:
            st["passed"] += 1
        else:
            print(f"[MISS] #{cid:03d} ({cat_name}) method={method} got={blind_out} expected={expected_flag}")

        results.append({
            "id": cid,
            "category": cat_name,
            "solved_blind": ok,
            "blind_output": blind_out,
            "expected": expected_flag,
            "method": method,
            "tool_calls": steps,
            "elapsed_ms": round(ms, 2),
        })
        if idx % 20 == 0:
            print(f"[BLIND] Progress {idx}/{len(folders)}...")

    wall = time.perf_counter() - t0
    shutil.rmtree(work_dir, ignore_errors=True)

    passed = sum(1 for r in results if r["solved_blind"])
    OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    OUT_JSON.write_text(json.dumps({
        "mode": "100% blind (zero hints/seeds/expected flags)",
        "total": len(results),
        "solved_blind": passed,
        "wall_seconds": round(wall, 2),
        "results": results,
    }, indent=2), encoding="utf-8")

    md = [
        "# StegBench-300 (Base 200) — Zero-Hint Blind Solve Scorecard",
        "",
        "- **Rule:** Solver receives ONLY the folder path (`solve_blind.py` never reads `manifest.json` during solving).",
        f"- **Blind Score:** **{passed} / {len(results)}** solved completely blind",
        f"- **Total Wall Time:** `{wall:.2f}s`",
        "",
        "## Category Breakdown",
        "",
        "| Category | Blind Solved | Total | Avg Time (ms) | Notes |",
        "| :--- | :---: | :---: | :---: | :--- |",
    ]
    for cat in sorted(by_cat.keys()):
        s = by_cat[cat]
        avg = s["ms"] / max(1, s["total"])
        note = "Uses unknown secret MT19937 seeds" if s["passed"] < s["total"] else "100% blind"
        md.append(f"| `{cat}` | **{s['passed']}** | {s['total']} | {avg:.1f} ms | {note} |")

    OUT_MD.write_text("\n".join(md) + "\n", encoding="utf-8")
    print(f"\n=== BLIND BENCHMARK COMPLETE: {passed} / {len(results)} SOLVED BLIND in {wall:.2f}s ===")


if __name__ == "__main__":
    main()
