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
HARD_ROOT = ROOT / "hard_100"
MANIFEST_PATH = ROOT / "hard_100_manifest.json"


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
OUT_MD = ROOT / "HARD_100_RESULTS.md"
OUT_JSON = ROOT / "solutions" / "hard_100_blind_results.json"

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


def blind_solve_hard_folder(folder: Path, work_dir: Path):
    """
    100% blind solver on hard_100 folders: receives ONLY folder path.
    Zero access to hard_100_manifest.json during solving.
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

    try:
        target = files[0]
        ext = target.suffix.lower()

        if ext == ".txt":
            _, hit = try_cmd(["text-stego", target])
            if hit:
                return hit, total_ms, steps, "text-stego"
            return None, total_ms, steps, "exhausted"

        if ext == ".bin":
            _, hit = try_cmd(["carve", target])
            if hit:
                return hit, total_ms, steps, "carve"
            _, hit = try_cmd(["crack-prng-xor", target, "--max-seed", "150000"])
            if hit:
                return hit, total_ms, steps, "crack-prng-xor"
            return None, total_ms, steps, "exhausted"

        if ext in (".jpg", ".jpeg"):
            out, hit = try_cmd(["inspect", target])
            if hit:
                return hit, total_ms, steps, "inspect(jpeg)"
            _, hit = try_cmd(["carve", target])
            if hit:
                return hit, total_ms, steps, "carve(jpeg)"
            return None, total_ms, steps, "exhausted"

        if ext == ".png":
            out, hit = try_cmd(["inspect", target])
            if hit:
                return hit, total_ms, steps, "inspect"

            # Step 1: Repair broken IHDR CRC dimensions if present
            if "IHDR" in out and ("CRC MISMATCH" in out or "CRC error" in out):
                repaired = tmp / "repaired.png"
                _, _ = try_cmd(["repair-png", target, "--max-dim", "512", "--out", repaired])
                if repaired.exists():
                    target = repaired
                    out, hit = try_cmd(["inspect", target])
                    if hit:
                        return hit, total_ms, steps, "repair-png->inspect"

            # Step 2: Reorder shuffled IDAT chunks if zlib failed
            if "IDAT zlib stream failed" in out or "Pixel decode warning" in out:
                reordered = tmp / "reordered.png"
                _, _ = try_cmd(["reorder-png", target, "--out", reordered])
                if reordered.exists():
                    target = reordered
                    out, hit = try_cmd(["inspect", target])
                    if hit:
                        return hit, total_ms, steps, "reorder-png->inspect"

            # Step 3: Indexed PNG (color_type=3) swapped/camouflaged PLTE palette recovery
            if "color_type=3" in out:
                p_gray = tmp / "p_gray.png"
                p_lsb = tmp / "p_lsb.png"
                _, _ = try_cmd(["recover-palette", target, "--out-gray", p_gray, "--out-lsb", p_lsb])
                if p_lsb.exists():
                    _, hit = try_cmd(["extract", p_lsb, "--bits", "r0", "--carve", "--max-bytes", "4096"])
                    if hit:
                        return hit, total_ms, steps, "recover-palette->extract(r0)"

            # Step 4: Wu-Tsai Pixel Value Differencing (PVD)
            _, hit = try_cmd(["pvd", target, "--channel", "0", "--max-bytes", "4096"])
            if hit:
                return hit, total_ms, steps, "pvd(ch0)"

            # Step 5: PRNG XOR stream inside LSB bytes (r0)
            lsb_bin = tmp / "lsb_r0.bin"
            _, _ = try_cmd(["extract", target, "--bits", "r0", "--max-bytes", "128", "--out", lsb_bin])
            if lsb_bin.exists():
                _, hit = try_cmd(["crack-prng-xor", lsb_bin, "--max-seed", "150000"])
                if hit:
                    return hit, total_ms, steps, "extract(r0)->crack-prng-xor"

            # Step 6: Unknown MT19937 PRNG pixel shuffle + XOR key cracker
            for bits in ("r0", "b0"):
                _, hit = try_cmd([
                    "crack-seed", target, "--bits", bits,
                    "--min-seed", "0", "--max-seed", "12000", "--xor", "--prefix-bytes", "64",
                ])
                if hit:
                    return hit, total_ms, steps, f"crack-seed({bits}+xor)"

            return None, total_ms, steps, "exhausted"

        return None, total_ms, steps, "unsupported"
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def main():
    work_dir = ROOT / "_hard100_work"
    if work_dir.exists():
        shutil.rmtree(work_dir)
    work_dir.mkdir()

    folders = []
    for cat_dir in sorted(p for p in HARD_ROOT.iterdir() if p.is_dir()):
        for ch_dir in sorted(p for p in cat_dir.iterdir() if p.is_dir()):
            folders.append((cat_dir.name, ch_dir))

    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    truth_by_id = {e["id"]: e for e in manifest["challenges"]}

    results = []
    by_cat = defaultdict(lambda: {"total": 0, "passed": 0, "ms": 0.0})
    t0 = time.perf_counter()

    for idx, (cat_name, ch_dir) in enumerate(folders, 1):
        cid = int(ch_dir.name.split("_", 1)[0])
        blind_out, ms, steps, method = blind_solve_hard_folder(ch_dir, work_dir)
        expected = truth_by_id[cid]["flag"]
        ok = blind_out == expected

        st = by_cat[cat_name]
        st["total"] += 1
        st["ms"] += ms
        if ok:
            st["passed"] += 1
        else:
            print(f"[MISS] #{cid:03d} ({cat_name}) method={method} got={blind_out} expected={expected}")

        results.append({
            "id": cid,
            "category": cat_name,
            "solved_blind": ok,
            "flag": blind_out,
            "expected": expected,
            "method": method,
            "tool_calls": steps,
            "elapsed_ms": round(ms, 2),
        })
        if idx % 20 == 0:
            print(f"[HARD-100 BLIND] Progress {idx}/{len(folders)}...")

    wall = time.perf_counter() - t0
    shutil.rmtree(work_dir, ignore_errors=True)

    passed = sum(1 for r in results if r["solved_blind"])
    OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    OUT_JSON.write_text(json.dumps({
        "mode": "100% blind Hard-100 Ultimate suite",
        "total": len(results),
        "solved_blind": passed,
        "wall_seconds": round(wall, 2),
        "results": results,
    }, indent=2), encoding="utf-8")

    md = [
        "# StegBench-300 (Hard-100) — Zero-Hint Blind Ultimate Scorecard",
        "",
        "- **Rule:** Solver receives ONLY the folder path (`solve_hard_100_blind.py` never reads `hard_100_manifest.json` during solving).",
        f"- **Blind Score:** **{passed} / {len(results)}** solved completely blind",
        f"- **Total Wall Time:** `{wall:.2f}s`",
        "",
        "| Category | Blind Solved | Total | Avg Time (ms) |",
        "| :--- | :---: | :---: | :---: |",
    ]
    for cat in sorted(by_cat.keys()):
        s = by_cat[cat]
        avg = s["ms"] / max(1, s["total"])
        md.append(f"| `{cat}` | **{s['passed']}** | {s['total']} | {avg:.1f} ms |")

    OUT_MD.write_text("\n".join(md) + "\n", encoding="utf-8")
    print(f"\n=== HARD-100 BLIND COMPLETE: {passed} / {len(results)} SOLVED BLIND in {wall:.2f}s ===")
    if passed != len(results):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
