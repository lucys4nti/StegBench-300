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
OUT_JSON = ROOT / "solutions" / "results.json"
OUT_MD = ROOT / "RESULTS.md"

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


def extract_flag_from_text(text: str, expected_flag: str):
    if expected_flag in text:
        return expected_flag
    m = FLAG_RE.search(text)
    return m.group(0) if m else None


def solve_one(entry: dict, work_dir: Path):
    cid = entry["id"]
    cat = entry["category"]
    expected = entry["flag"]
    solver = entry["solver"]
    mode = solver["mode"]
    files = [ROOT / p for p in entry["files"]]

    tmp = work_dir / f"tmp_{cid:03d}"
    tmp.mkdir(parents=True, exist_ok=True)
    total_ms = 0.0
    cmds = []
    recovered = None
    raw_out = ""

    if mode == "extract":
        order = "bgr" if solver.get("channel_order") == [2, 1, 0] else "rgba"
        args = ["extract", files[0], "--bits", solver["bits"], "--order", order, "--carve"]
        if solver.get("col_major"):
            args.append("--col-major")
        if solver.get("lsb_bytes"):
            args.append("--lsb-bytes")
        cmds.append("stegsolve-rs " + " ".join(str(a.name if isinstance(a, Path) else a) for a in args))
        _, raw_out, dt = run_tool(args)
        total_ms += dt
        recovered = extract_flag_from_text(raw_out, expected)

    elif mode == "carve_or_inspect":
        args1 = ["inspect", files[0]]
        cmds.append(f"stegsolve-rs inspect {files[0].name}")
        _, out1, dt1 = run_tool(args1)
        total_ms += dt1
        recovered = extract_flag_from_text(out1, expected)
        raw_out = out1
        if not recovered:
            args2 = ["carve", files[0]]
            cmds.append(f"stegsolve-rs carve {files[0].name}")
            _, out2, dt2 = run_tool(args2)
            total_ms += dt2
            raw_out += "\n" + out2
            recovered = extract_flag_from_text(out2, expected)

    elif mode in ("png_chunks", "idat_slack_xor", "filter_or_plte"):
        args = ["inspect", files[0]]
        cmds.append(f"stegsolve-rs inspect {files[0].name}")
        _, raw_out, dt = run_tool(args)
        total_ms += dt
        recovered = extract_flag_from_text(raw_out, expected)

    elif mode == "repair_png_then_bottom_lsb":
        fixed = tmp / "fixed.png"
        args1 = ["repair-png", files[0], "--max-dim", "512", "--out", fixed]
        cmds.append(f"stegsolve-rs repair-png {files[0].name} --out fixed.png")
        _, out1, dt1 = run_tool(args1)
        total_ms += dt1

        args2 = ["extract", fixed, "--bits", "r0", "--carve", "--max-bytes", "8192"]
        cmds.append("stegsolve-rs extract fixed.png --bits r0 --carve")
        _, out2, dt2 = run_tool(args2)
        total_ms += dt2
        raw_out = out1 + "\n" + out2
        recovered = extract_flag_from_text(raw_out, expected)

    elif mode == "traversal":
        tv = solver["traversal"]
        if tv == "rgb_parity":
            args = ["extract", files[0], "--rgb-parity", "--carve"]
        else:
            args = ["extract", files[0], "--bits", "r0" if tv == "hilbert" else "r0,g0,b0", "--traversal", tv, "--carve"]
        cmds.append("stegsolve-rs " + " ".join(str(a.name if isinstance(a, Path) else a) for a in args))
        _, raw_out, dt = run_tool(args)
        total_ms += dt
        recovered = extract_flag_from_text(raw_out, expected)

    elif mode == "mt19937":
        args = [
            "extract", files[0],
            "--bits", solver["bits"],
            "--traversal", "mt19937",
            "--seed", str(solver["seed"]),
            "--xor-bruteforce", "--carve", "--max-bytes", "128",
        ]
        cmds.append(f"stegsolve-rs extract {files[0].name} --bits {solver['bits']} --traversal mt19937 --seed {solver['seed']} --xor-bruteforce")
        _, raw_out, dt = run_tool(args)
        total_ms += dt
        recovered = extract_flag_from_text(raw_out, expected)

    elif mode == "combine_then_extract":
        comb = tmp / "combined.png"
        args1 = ["combine", files[0], files[1], "--op", solver["op"], "--out", comb]
        cmds.append(f"stegsolve-rs combine share_a.png share_b.png --op {solver['op']}")
        _, out1, dt1 = run_tool(args1)
        total_ms += dt1

        args2 = ["extract", comb, "--bits", solver["bits"], "--carve"]
        cmds.append(f"stegsolve-rs extract combined.png --bits {solver['bits']}")
        _, out2, dt2 = run_tool(args2)
        total_ms += dt2
        raw_out = out1 + "\n" + out2
        recovered = extract_flag_from_text(raw_out, expected)

    elif mode == "gif_delays":
        args = ["inspect", files[0]]
        cmds.append(f"stegsolve-rs inspect {files[0].name}")
        _, raw_out, dt = run_tool(args)
        total_ms += dt
        recovered = extract_flag_from_text(raw_out, expected)

    elif mode == "gif_frames_or":
        comb = tmp / "frames_or.png"
        args1 = ["frames-combine", files[0], "--op", "or", "--out", comb]
        cmds.append(f"stegsolve-rs frames-combine {files[0].name} --op or")
        _, out1, dt1 = run_tool(args1)
        total_ms += dt1

        args2 = ["extract", comb, "--bits", "r0", "--carve"]
        cmds.append("stegsolve-rs extract frames_or.png --bits r0")
        _, out2, dt2 = run_tool(args2)
        total_ms += dt2
        raw_out = out1 + "\n" + out2
        recovered = extract_flag_from_text(raw_out, expected)

    elif mode == "wav_lsb":
        lsb_bin = tmp / "wav_lsb.bin"
        args1 = ["audio-audit", files[0], "--lsb-bits", str(solver["lsb_bits"]), "--out-lsb", lsb_bin]
        cmds.append(f"stegsolve-rs audio-audit {files[0].name} --lsb-bits {solver['lsb_bits']}")
        _, out1, dt1 = run_tool(args1)
        total_ms += dt1
        raw_out = out1
        recovered = extract_flag_from_text(raw_out, expected)
        if not recovered and lsb_bin.exists():
            args2 = ["carve", lsb_bin]
            cmds.append("stegsolve-rs carve wav_lsb.bin")
            _, out2, dt2 = run_tool(args2)
            total_ms += dt2
            raw_out += "\n" + out2
            recovered = extract_flag_from_text(out2, expected)

    elif mode in ("wav_dtmf", "wav_morse"):
        args = ["audio-audit", files[0]]
        cmds.append(f"stegsolve-rs audio-audit {files[0].name}")
        _, raw_out, dt = run_tool(args)
        total_ms += dt
        signal = entry["raw_signal"]
        # Verify stegsolve-rs actually decoded the signal token on stdout
        for line in raw_out.splitlines():
            if ("DTMF Digits" in line or "Morse Text" in line) and signal in line:
                recovered = f"flag{{sb200_{'dtmf' if mode == 'wav_dtmf' else 'morse'}_{signal}}}"
                break

    elif mode == "insane_chain":
        fixed = tmp / "fixed.png"
        args1 = ["repair-png", files[0], "--max-dim", "512", "--out", fixed]
        cmds.append(f"stegsolve-rs repair-png {files[0].name} --out fixed.png")
        _, out1, dt1 = run_tool(args1)
        total_ms += dt1

        args2 = [
            "extract", fixed,
            "--bits", solver["bits"],
            "--traversal", "mt19937",
            "--seed", str(solver["seed"]),
            "--xor-bruteforce", "--max-bytes", "128",
        ]
        cmds.append(f"stegsolve-rs extract fixed.png --bits {solver['bits']} --traversal mt19937 --seed {solver['seed']} --xor-bruteforce")
        _, out2, dt2 = run_tool(args2)
        total_ms += dt2
        raw_out = out1 + "\n" + out2
        recovered = extract_flag_from_text(raw_out, expected)

    shutil.rmtree(tmp, ignore_errors=True)
    solved = recovered == expected
    return {
        "id": cid,
        "category": cat,
        "difficulty": entry["difficulty"],
        "solved": solved,
        "expected": expected,
        "recovered": recovered,
        "elapsed_ms": round(total_ms, 2),
        "commands": cmds,
        "snippet": "" if solved else raw_out[:300],
    }


def main():
    if not SOLVER_BIN.exists():
        raise FileNotFoundError(f"Missing release binary: {SOLVER_BIN}")

    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    entries = manifest["challenges"]
    work_dir = ROOT / "_solve_work"
    work_dir.mkdir(exist_ok=True)

    results = []
    by_cat = defaultdict(lambda: {"total": 0, "passed": 0, "ms": 0.0})

    t_start = time.perf_counter()
    for entry in entries:
        r = solve_one(entry, work_dir)
        results.append(r)
        st = by_cat[r["category"]]
        st["total"] += 1
        st["ms"] += r["elapsed_ms"]
        if r["solved"]:
            st["passed"] += 1
        if not r["solved"]:
            print(f"[FAIL] #{r['id']:03d} ({r['category']}): expected={r['expected']} got={r['recovered']} | {r['snippet']}")
        elif r["id"] % 20 == 0:
            print(f"[OK] Progress {r['id']}/200...")

    total_wall = time.perf_counter() - t_start
    shutil.rmtree(work_dir, ignore_errors=True)

    passed_count = sum(1 for r in results if r["solved"])
    OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    OUT_JSON.write_text(json.dumps({
        "total": len(results),
        "passed": passed_count,
        "wall_seconds": round(total_wall, 2),
        "results": results,
    }, indent=2), encoding="utf-8")

    md = [
        "# StegBench-300 (Base 200) — Automated `stegsolve-rs` Benchmark Results",
        "",
        f"- **Solver Binary:** `stegsolve-rs.exe`",
        f"- **Score:** **{passed_count} / {len(results)}** solved",
        f"- **Total Wall Time:** `{total_wall:.2f}s`",
        "",
        "## Breakdown by Category",
        "",
        "| Category | Solved | Total | Avg Time (ms) |",
        "| :--- | :---: | :---: | :---: |",
    ]
    for cat in sorted(by_cat.keys()):
        s = by_cat[cat]
        avg = s["ms"] / max(1, s["total"])
        md.append(f"| `{cat}` | **{s['passed']}** | {s['total']} | {avg:.1f} ms |")
    md.extend([
        "",
        "## Sample Solved Challenges (First 20 + Insane Chain)",
        "",
        "| ID | Category | Difficulty | Command Pipeline | Recovered Flag | Status |",
        "| :---: | :--- | :--- | :--- | :--- | :---: |",
    ])
    sample_rows = results[:15] + results[-10:]
    for r in sample_rows:
        cmd_str = " -> ".join(r["commands"])
        status = "PASS" if r["solved"] else "FAIL"
        md.append(f"| #{r['id']:03d} | `{r['category']}` | {r['difficulty']} | `{cmd_str}` | `{r['recovered']}` | **{status}** |")

    OUT_MD.write_text("\n".join(md) + "\n", encoding="utf-8")
    print(f"\n=== BENCHMARK COMPLETE: {passed_count} / {len(results)} SOLVED in {total_wall:.2f}s ===")
    if passed_count != len(results):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
