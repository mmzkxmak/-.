#!/usr/bin/env python3
"""Full extraction pipeline for a bundletool .apks archive (Mnara.apks).

Stages
  1. open the outer .apks, extract its split APKs
  2. walk every entry of every split
  3. bundle entries: ACTR\\x01 -> decrypt (AES-256 custom CTR) -> UnityFS
                     UnityFS         -> used as-is
  4. load each bundle with UnityPy and export its objects
       text   : TextAsset payloads
       full   : TextAsset, Texture2D/Sprite (PNG), AudioClip (WAV), Font, Shader,
                Mesh (when UnityPy can), plus every non-bundle entry of the splits
  5. write summary.md, summary.json, manifest.csv, errors.log

Keys are read from --master-key/--iv-master-key or from the environment
(ACTR_MASTER_KEY / ACTR_IV_MASTER_KEY).  Without them ACTR entries are skipped.

Usage
  python tools/mnara_pipeline.py Mnara.apks out --mode full --workers 4
"""
from __future__ import annotations

import argparse
import base64
import collections
import csv
import hashlib
import hmac
import io
import json
import os
import re
import sys
import subprocess
import tempfile
import time
import zipfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import mnara_analysis as analysis  # noqa: E402  (local module next to this file)
import mnara_study as code_study  # noqa: E402
import mnara_il2cpp as il2cpp  # noqa: E402
import mnara_gm_study as gm_study  # noqa: E402
import gm_patch  # noqa: E402
import gm_verify  # noqa: E402

MASK64 = (1 << 64) - 1
ACTR_MAGIC = b"ACTR\x01"


# --------------------------------------------------------------------------- #
# ACTR decryption (same construction documented in ACTR_DECRYPTION_AR.txt)
# --------------------------------------------------------------------------- #
def normalize_bundle_id(value: str) -> str:
    value = value.replace("\\", "/")
    while value.startswith("./"):
        value = value[2:]
    return value.lower()


def derive_iv(bundle_name: str, iv_master_key: bytes) -> bytes:
    message = ("IV|" + normalize_bundle_id(bundle_name)).encode("utf-8")
    return hmac.new(iv_master_key, message, hashlib.sha256).digest()[:16]


def decrypt_payload(payload: bytes, key: bytes, iv: bytes) -> bytes:
    from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes

    result = bytearray(payload)
    encryptor = Cipher(algorithms.AES(key), modes.ECB()).encryptor()
    low = int.from_bytes(iv[8:16], "little")
    high = int.from_bytes(iv[0:8], "little")
    for offset in range(0, len(payload), 16):
        block_index = offset >> 4
        total = low + block_index
        counter = ((high + (total >> 64)) & MASK64).to_bytes(8, "little") + (
            total & MASK64
        ).to_bytes(8, "little")
        keystream = encryptor.update(counter)
        count = min(16, len(payload) - offset)
        for j in range(count):
            result[offset + j] ^= keystream[j]
    return bytes(result)


def sha256_file(path: str) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def load_b64_key(raw: str | None, label: str, allowed_lengths: tuple[int, ...]) -> tuple[bytes | None, str | None]:
    """Decode a Base64 key, tolerating pasted whitespace, quotes and lost padding."""
    if not raw or not raw.strip():
        return None, None
    value = raw.strip().strip('"').strip("'")
    value = "".join(value.split())
    value += "=" * ((-len(value)) % 4)
    try:
        data = base64.b64decode(value, validate=True)
    except Exception as exc:
        return None, f"{label} is not valid Base64 ({exc}); length after cleanup: {len(value)}"
    if len(data) not in allowed_lengths:
        return None, (
            f"{label} decodes to {len(data)} bytes, expected one of {allowed_lengths}. "
            "Check that the whole value was pasted."
        )
    return data, None


def safe_name(value: object, limit: int = 120) -> str:
    text = re.sub(r"[^A-Za-z0-9_.-]+", "_", str(value)).strip("_")
    return (text or "unnamed")[:limit]


# --------------------------------------------------------------------------- #
# Bundle export
# --------------------------------------------------------------------------- #
def export_bundle(job: dict) -> dict:
    """Worker: load one decrypted/plain bundle and export its objects."""
    import UnityPy

    path = job["path"]
    bundle = job["bundle"]
    outdir = job["outdir"]
    mode = job["mode"]
    cap_bytes = job["cap_bytes"]

    record = {
        "bundle": bundle,
        "entry": job["entry"],
        "split": job["split"],
        "input_bytes": job["input_bytes"],
        "encrypted": job["encrypted"],
        "objects": 0,
        "types": {},
        "exported": 0,
        "exported_bytes": 0,
        "errors": [],
    }

    if job.get("error"):
        record["errors"].append(job["error"])
        return record

    try:
        with open(path, "rb") as fh:
            payload = fh.read()
    except Exception as exc:  # pragma: no cover
        record["errors"].append(f"read {exc!r}")
        return record

    if not payload.startswith(b"UnityFS"):
        record["errors"].append("not a UnityFS payload after decryption")
        return record

    try:
        env = UnityPy.load(payload)
        objects = list(env.objects)
    except Exception as exc:
        record["errors"].append(f"UnityPy.load {exc!r}")
        return record

    record["objects"] = len(objects)
    counts = collections.Counter(obj.type.name for obj in objects)
    record["types"] = dict(counts)

    bundle_dir = os.path.join(outdir, safe_name(bundle))
    written = 0
    written_bytes = 0
    files: list[list] = []

    def write(rel_path: str, data: bytes) -> bool:
        nonlocal written, written_bytes
        if cap_bytes and written_bytes + len(data) > cap_bytes:
            return False
        target = os.path.join(bundle_dir, rel_path)
        os.makedirs(os.path.dirname(target), exist_ok=True)
        with open(target, "wb") as fh:
            fh.write(data)
        written += 1
        written_bytes += len(data)
        files.append([rel_path, len(data)])
        return True

    for obj in objects:
        kind = obj.type.name
        try:
            if kind == "TextAsset":
                data = obj.read()
                script = getattr(data, "m_Script", None)
                if script is None:
                    script = getattr(data, "script", b"")
                if isinstance(script, str):
                    script = script.encode("utf-8", "replace")
                name = safe_name(getattr(data, "m_Name", "") or "text")
                if write(f"text/{name}__{obj.path_id}.txt", script):
                    record["exported"] += 1
                    record["exported_bytes"] += len(script)
                continue

            if mode != "full":
                continue

            if kind in ("Texture2D", "Sprite"):
                data = obj.read()
                image = getattr(data, "image", None)
                if image is None:
                    continue
                buf = io.BytesIO()
                image.save(buf, format="PNG")
                payload_png = buf.getvalue()
                name = safe_name(getattr(data, "m_Name", "") or kind.lower())
                if write(f"{kind.lower()}/{name}__{obj.path_id}.png", payload_png):
                    record["exported"] += 1
                    record["exported_bytes"] += len(payload_png)
                continue

            if kind == "AudioClip":
                data = obj.read()
                samples = getattr(data, "samples", None) or {}
                name = safe_name(getattr(data, "m_Name", "") or "audio")
                for sample_name, payload_wav in samples.items():
                    data_bytes = payload_wav if isinstance(payload_wav, bytes) else bytes(payload_wav)
                    if write(f"audio/{name}__{safe_name(sample_name)}.wav", data_bytes):
                        record["exported"] += 1
                        record["exported_bytes"] += len(data_bytes)
                continue

            if kind == "Font":
                data = obj.read()
                font_data = getattr(data, "m_FontData", None)
                name = safe_name(getattr(data, "m_Name", "") or "font")
                if isinstance(font_data, (bytes, bytearray)) and font_data:
                    if write(f"font/{name}.ttf", bytes(font_data)):
                        record["exported"] += 1
                        record["exported_bytes"] += len(font_data)
                continue

            if kind in ("Shader", "TextAsset"):
                data = obj.read()
                script = getattr(data, "m_Script", b"")
                if isinstance(script, str):
                    script = script.encode("utf-8", "replace")
                name = safe_name(getattr(data, "m_Name", "") or kind.lower())
                if isinstance(script, (bytes, bytearray)) and script:
                    if write(f"shader/{name}.shader", bytes(script)):
                        record["exported"] += 1
                        record["exported_bytes"] += len(script)
                continue

            if kind == "Mesh":
                data = obj.read()
                exporter = getattr(data, "export", None)
                if exporter is None:
                    continue
                obj_text = exporter()
                name = safe_name(getattr(data, "m_Name", "") or "mesh")
                if isinstance(obj_text, str) and obj_text:
                    payload_obj = obj_text.encode("utf-8", "replace")
                    if write(f"mesh/{name}.obj", payload_obj):
                        record["exported"] += 1
                        record["exported_bytes"] += len(payload_obj)
                continue
        except Exception as exc:
            if len(record["errors"]) < 20:
                record["errors"].append(f"{kind} {obj.path_id}: {exc!r}")

    record["files"] = files
    return record


# --------------------------------------------------------------------------- #
# Worker processes
#
# UnityPy can segfault on some bundles (and on interpreter shutdown), which kills
# a ProcessPoolExecutor outright.  Each worker therefore runs in its own short
# lived subprocess that appends one JSON line per finished bundle, so a crash
# only costs the bundle that crashed.
# --------------------------------------------------------------------------- #
def run_worker(batch_path: str, out_path: str) -> int:
    with open(batch_path, encoding="utf-8") as fh:
        jobs = json.load(fh)
    with open(out_path, "a", encoding="utf-8") as out:
        for job in jobs:
            try:
                record = export_bundle(job)
            except BaseException as exc:  # noqa: BLE001 - a crash must not stop the batch
                record = {
                    "bundle": job["bundle"],
                    "entry": job["entry"],
                    "split": job["split"],
                    "input_bytes": job["input_bytes"],
                    "encrypted": job["encrypted"],
                    "objects": 0,
                    "types": {},
                    "exported": 0,
                    "exported_bytes": 0,
                    "errors": [f"worker {exc!r}"],
                }
            out.write(json.dumps(record, ensure_ascii=False) + "\n")
            out.flush()
            os.fsync(out.fileno())
    sys.stdout.flush()
    os._exit(0)


def export_jobs(
    jobs: list[dict], workers: int, workdir: str, batch_size: int = 8, max_rounds: int = 6
) -> list[dict]:
    """Run jobs in short-lived subprocess batches, surviving segfaulting bundles.

    UnityPy can crash the interpreter on some bundles, so every batch runs in its
    own process and reports one JSON line per finished bundle.  Whatever a crash
    swallows is retried with a smaller batch (down to one bundle per process).
    """

    def key(job: dict) -> str:
        return job["entry"] + "|" + job["bundle"]

    results: dict[str, dict] = {}
    remaining = list(jobs)
    attempt = 0
    size = max(1, batch_size)

    while remaining and attempt < max_rounds:
        attempt += 1
        rounds_dir = os.path.join(workdir, f"round{attempt}")
        os.makedirs(rounds_dir, exist_ok=True)
        batches = [remaining[i : i + size] for i in range(0, len(remaining), size)]
        queue = list(enumerate(batches))
        active: list[tuple[dict, str, subprocess.Popen]] = []
        finished = 0

        def collect(out_path: str) -> None:
            if not os.path.exists(out_path):
                return
            with open(out_path, encoding="utf-8") as fh:
                for line in fh:
                    line = line.strip()
                    if not line:
                        continue
                    try:
                        record = json.loads(line)
                    except json.JSONDecodeError:
                        continue
                    results[record["entry"] + "|" + record["bundle"]] = record

        while queue or active:
            while queue and len(active) < workers:
                index, batch = queue.pop(0)
                batch_path = os.path.join(rounds_dir, f"batch{index}.json")
                out_path = os.path.join(rounds_dir, f"batch{index}.jsonl")
                with open(batch_path, "w", encoding="utf-8") as fh:
                    json.dump(batch, fh)
                proc = subprocess.Popen(
                    [
                        sys.executable,
                        os.path.abspath(__file__),
                        "--worker-batch",
                        batch_path,
                        "--worker-out",
                        out_path,
                    ],
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                )
                active.append((batch, out_path, proc))
            time.sleep(0.2)
            for item in list(active):
                batch, out_path, proc = item
                if proc.poll() is None:
                    continue
                active.remove(item)
                collect(out_path)
                finished += 1
                if finished % 20 == 0:
                    print(
                        f"[export] {len(results)}/{len(jobs)} bundles done, "
                        f"{len(active)} worker(s) running",
                        flush=True,
                    )

        remaining = [job for job in remaining if key(job) not in results]
        if remaining:
            print(
                f"[warn] {len(remaining)} bundle(s) lost to crashed workers; "
                f"retrying with batch size {max(1, size // 2)}",
                flush=True,
            )
        size = max(1, size // 2)

    for job in remaining:
        results[key(job)] = {
            "bundle": job["bundle"],
            "entry": job["entry"],
            "split": job["split"],
            "input_bytes": job["input_bytes"],
            "encrypted": job["encrypted"],
            "objects": 0,
            "types": {},
            "exported": 0,
            "exported_bytes": 0,
            "errors": ["worker crashed repeatedly (UnityPy segfault); bundle skipped"],
        }
    return list(results.values())


# --------------------------------------------------------------------------- #
# Analysis of the exported text assets (Lua modules and config tables)
# --------------------------------------------------------------------------- #
REQUIRE_RE = re.compile(r"""require\s*\(?\s*["']([^"']+)["']""")
FUNCTION_RE = re.compile(r"\bfunction\b")
LOCAL_RE = re.compile(r"\blocal\b")


def analyse_exports(export_dir: str, outdir: str) -> dict:
    modules = []
    requires = collections.Counter()
    kinds = collections.Counter()
    kind_bytes = collections.Counter()
    packages = collections.Counter()
    package_bytes = collections.Counter()

    if not os.path.isdir(export_dir):
        return {"text_files": 0, "lua_files": 0, "lua_bytes": 0, "config_files": 0,
                "other_files": 0, "binary_files": 0, "modules": [], "requires": []}

    for bundle_dir in sorted(os.listdir(export_dir)):
        text_dir = os.path.join(export_dir, bundle_dir, "text")
        if not os.path.isdir(text_dir):
            continue
        for filename in sorted(os.listdir(text_dir)):
            path = os.path.join(text_dir, filename)
            if not os.path.isfile(path):
                continue
            with open(path, "rb") as fh:
                payload = fh.read()
            asset = filename.rsplit("__", 1)[0]
            size = len(payload)
            try:
                text = payload.decode("utf-8")
            except UnicodeDecodeError:
                kinds["binary"] += 1
                kind_bytes["binary"] += size
                continue
            stripped = text.lstrip()
            if "function" in text or "local " in text or "require" in text:
                kind = "lua"
            elif stripped[:1] in ("{", "["):
                kind = "config"
            else:
                kind = "other"
            found_requires = REQUIRE_RE.findall(text)
            for target in found_requires:
                requires[target] += 1
            kinds[kind] += 1
            kind_bytes[kind] += size
            package = asset.split(".")[0].split("/")[0]
            packages[package] += 1
            package_bytes[package] += size
            if kind == "lua":
                modules.append(
                    {
                        "asset": asset,
                        "bundle": bundle_dir,
                        "bytes": size,
                        "functions": len(FUNCTION_RE.findall(text)),
                        "locals": len(LOCAL_RE.findall(text)),
                        "requires": len(found_requires),
                        "targets": ";".join(sorted(set(found_requires))[:20]),
                    }
                )

    modules.sort(key=lambda item: -item["bytes"])
    with open(os.path.join(outdir, "lua_modules.csv"), "w", newline="", encoding="utf-8") as fh:
        writer = csv.writer(fh)
        writer.writerow(["asset", "bundle", "bytes", "functions", "locals", "requires", "targets"])
        for item in modules:
            writer.writerow(
                [item["asset"], item["bundle"], item["bytes"], item["functions"],
                 item["locals"], item["requires"], item["targets"]]
            )

    lines = [
        "# Text assets analysis",
        "",
        f"- text assets: {sum(kinds.values()):,} — lua: {kinds['lua']:,} · config: {kinds['config']:,}"
        f" · other: {kinds['other']:,} · binary: {kinds['binary']:,}",
        f"- bytes — lua: {kind_bytes['lua'] / (1 << 20):.1f} MiB · config: {kind_bytes['config'] / (1 << 20):.1f} MiB",
        f"- functions declared: {sum(m['functions'] for m in modules):,}",
        f"- distinct require targets: {len(requires):,}",
        "",
        "## Largest Lua modules",
        "",
        "| module | bundle | KiB | functions | requires |",
        "| --- | --- | --- | --- | --- |",
    ]
    for item in modules[:25]:
        lines.append(
            f"| `{item['asset']}` | `{item['bundle']}` | {item['bytes'] / 1024:.0f} | "
            f"{item['functions']} | {item['requires']} |"
        )
    lines += ["", "## Most required modules", "", "| target | refs |", "| --- | --- |"]
    for target, count in requires.most_common(25):
        lines.append(f"| `{target}` | {count} |")
    lines += ["", "## Top packages", "", "| package | assets | MiB |", "| --- | --- | --- |"]
    for package, count in packages.most_common(20):
        lines.append(f"| `{package}` | {count} | {package_bytes[package] / (1 << 20):.2f} |")
    with open(os.path.join(outdir, "lua_report.md"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines) + "\n")

    return {
        "text_files": sum(kinds.values()),
        "lua_files": kinds["lua"],
        "lua_bytes": kind_bytes["lua"],
        "config_files": kinds["config"],
        "other_files": kinds["other"],
        "binary_files": kinds["binary"],
        "require_targets": len(requires),
        "modules": modules[:40],
        "requires": requires.most_common(40),
    }


# --------------------------------------------------------------------------- #
# Main
# --------------------------------------------------------------------------- #
def _git_checkpoint(root: str, paths: list[str], message: str) -> None:
    """Commit+push the progress files from inside the job so a killed run still reports."""
    if os.environ.get("GITHUB_ACTIONS") != "true":
        return
    branch = os.environ.get("GITHUB_REF_NAME", "")
    if not branch:
        return
    def run(args: list[str]) -> int:
        return subprocess.run(
            args, cwd=root, capture_output=True, text=True, check=False
        ).returncode

    try:
        run(["git", "add", "-f", *paths])
        if run(["git", "diff", "--cached", "--quiet"]) == 0:
            return
        run(
            [
                "git",
                "-c",
                "user.name=github-actions[bot]",
                "-c",
                "user.email=41898282+github-actions[bot]@users.noreply.github.com",
                "commit",
                "-q",
                "-m",
                message,
            ]
        )
        if run(["git", "push", "-q", "origin", f"HEAD:{branch}"]) != 0:
            run(["git", "fetch", "-q", "origin", branch])
            run(["git", "rebase", "-q", "FETCH_HEAD"])
            run(["git", "push", "-q", "origin", f"HEAD:{branch}"])
    except OSError:
        pass


def _mark(outdir: str, stage: str, checkpoint: bool = False) -> None:
    """Append a progress line so a killed run still says where it died."""
    import resource
    import shutil
    import time

    peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024.0
    free = shutil.disk_usage(outdir).free / (1 << 30) if os.path.isdir(outdir) else 0.0
    line = f"{time.strftime('%H:%M:%S')} {stage} peak_rss={peak:.0f}MiB free_disk={free:.1f}GiB"
    print(f"[stage] {line}", flush=True)
    try:
        os.makedirs(outdir, exist_ok=True)
        with open(os.path.join(outdir, "progress.txt"), "a", encoding="utf-8") as fh:
            fh.write(line + "\n")
    except OSError:
        return
    if checkpoint:
        root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        rel = os.path.relpath(os.path.join(outdir, "progress.txt"), root)
        log_path = os.path.join(root, "logs", "pipeline.log")
        paths = [rel]
        try:
            os.makedirs(os.path.dirname(log_path), exist_ok=True)
            with open(os.path.join(root, "pipeline.log"), "rb") as src:
                src.seek(0, os.SEEK_END)
                size = src.tell()
                src.seek(max(0, size - 120000))
                tail = src.read()
            with open(log_path, "wb") as dst:
                dst.write(tail)
            paths.append(os.path.relpath(log_path, root))
        except OSError:
            pass
        _git_checkpoint(root, paths, f"CI: checkpoint {stage} [skip ci]")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("apks", nargs="?")
    ap.add_argument("outdir", nargs="?")
    ap.add_argument("--mode", choices=["inventory", "text", "raw", "full"], default="text")
    ap.add_argument("--workers", type=int, default=max(1, min(8, (os.cpu_count() or 2))))
    ap.add_argument("--master-key", default=os.environ.get("ACTR_MASTER_KEY"))
    ap.add_argument("--iv-master-key", default=os.environ.get("ACTR_IV_MASTER_KEY"))
    ap.add_argument("--limit", type=int, default=0, help="only the first N bundles")
    ap.add_argument("--max-output-gb", type=float, default=8.0)
    ap.add_argument("--skip-raw", action="store_true", help="do not dump non-bundle entries")
    ap.add_argument("--batch-size", type=int, default=8, help="bundles per worker process")
    ap.add_argument("--no-analyse", action="store_true", help="skip configs/l10n/graph/fts/zip stage")
    ap.add_argument("--worker-batch", help=argparse.SUPPRESS)
    ap.add_argument("--worker-out", help=argparse.SUPPRESS)
    args = ap.parse_args()

    if args.worker_batch and args.worker_out:
        return run_worker(args.worker_batch, args.worker_out)
    if not args.apks or not args.outdir:
        ap.error("apks and outdir are required unless --worker-batch/--worker-out are given")

    key, key_error = load_b64_key(args.master_key, "ACTR_MASTER_KEY", (16, 24, 32))
    iv_key, iv_error = load_b64_key(args.iv_master_key, "ACTR_IV_MASTER_KEY", (32,))
    key_error = key_error or iv_error
    if key_error:
        print(f"::error::{key_error}", flush=True)
        print(f"ERROR: {key_error}", flush=True)
        print(
            "ERROR: continuing without ACTR decryption - the 98 encrypted bundles "
            "will be listed as skipped.",
            flush=True,
        )
    can_decrypt = bool(key and iv_key)

    outdir = os.path.abspath(args.outdir)
    export_dir = os.path.join(outdir, "export")
    os.makedirs(export_dir, exist_ok=True)
    cap_bytes = int(args.max_output_gb * (1 << 30))

    started = time.time()
    rows: list[list[object]] = []
    records: list[dict] = []
    raw_written = 0
    raw_bytes = 0
    skipped_acTR = 0
    split_info = []

    with tempfile.TemporaryDirectory() as tmp, zipfile.ZipFile(args.apks) as apks:
        for info in apks.infolist():
            if info.is_dir() or not info.filename.lower().endswith((".apk", ".zip")):
                continue
            split_name = os.path.basename(info.filename)
            split_path = os.path.join(tmp, split_name)
            print(f"[extract] {split_name} ({info.file_size:,} B)", flush=True)
            with apks.open(info) as src, open(split_path, "wb") as dst:
                while True:
                    chunk = src.read(1 << 20)
                    if not chunk:
                        break
                    dst.write(chunk)

            bundles = []
            with zipfile.ZipFile(split_path) as split:
                entries = [e for e in split.infolist() if not e.is_dir()]
                bundles = [
                    e
                    for e in entries
                    if e.filename.lower().endswith((".bundle", ".unity3d", ".assets"))
                ]
                if args.mode == "raw":
                    bundles = []
                if args.limit:
                    bundles = bundles[: args.limit]
                split_info.append(
                    {"name": split_name, "entries": len(entries), "bundles": len(bundles)}
                )

                # non-bundle entries (dex, il2cpp, metadata, config, ...)
                bundle_names = {entry.filename for entry in bundles}
                if args.mode in ("full", "raw") and not args.skip_raw:
                    for entry in entries:
                        if entry.filename in bundle_names:
                            continue
                        if entry.file_size > (256 << 20):
                            continue
                        target = os.path.join(
                            export_dir, "raw", safe_name(split_name), entry.filename
                        )
                        os.makedirs(os.path.dirname(target), exist_ok=True)
                        with split.open(entry) as src, open(target, "wb") as dst:
                            while True:
                                chunk = src.read(1 << 20)
                                if not chunk:
                                    break
                                dst.write(chunk)
                        raw_written += 1
                        raw_bytes += entry.file_size

                jobs = []
                pending = os.path.join(tmp, "pending")
                os.makedirs(pending, exist_ok=True)
                for index, entry in enumerate(bundles):
                    with split.open(entry) as src:
                        payload = src.read()
                    encrypted = payload.startswith(ACTR_MAGIC)
                    if encrypted:
                        if not can_decrypt:
                            skipped_acTR += 1
                            continue
                        try:
                            name = os.path.basename(entry.filename)
                            payload = decrypt_payload(payload[5:], key, derive_iv(name, iv_key))
                        except Exception as exc:
                            records.append(
                                {
                                    "bundle": os.path.basename(entry.filename),
                                    "entry": entry.filename,
                                    "split": split_name,
                                    "input_bytes": 0,
                                    "encrypted": True,
                                    "objects": 0,
                                    "types": {},
                                    "exported": 0,
                                    "exported_bytes": 0,
                                    "errors": [f"decrypt {exc!r}"],
                                }
                            )
                            continue
                    elif not payload.startswith(b"UnityFS"):
                        continue
                    job_path = os.path.join(pending, f"{split_name}.{index}.bin")
                    with open(job_path, "wb") as fh:
                        fh.write(payload)
                    jobs.append(
                        {
                            "path": job_path,
                            "bundle": os.path.basename(entry.filename),
                            "entry": entry.filename,
                            "split": split_name,
                            "input_bytes": len(payload),
                            "encrypted": encrypted,
                            "outdir": export_dir,
                            "mode": args.mode,
                            "cap_bytes": cap_bytes,
                        }
                    )
                    del payload
                print(f"[queue] {split_name}: {len(jobs)} bundle(s)", flush=True)

                if args.mode == "inventory":
                    for job in jobs:
                        records.append(
                            {
                                "bundle": job["bundle"],
                                "entry": job["entry"],
                                "split": job["split"],
                                "input_bytes": job["input_bytes"],
                                "encrypted": job["encrypted"],
                                "objects": 0,
                                "types": {},
                                "exported": 0,
                                "exported_bytes": 0,
                                "errors": [],
                            }
                        )
                        for job_path in [job["path"]]:
                            if os.path.exists(job_path):
                                os.remove(job_path)
                else:
                    if jobs:
                        print(
                            f"[export] {split_name}: {len(jobs)} bundle(s), "
                            f"{args.workers} worker(s)",
                            flush=True,
                        )
                        records.extend(
                            export_jobs(
                                jobs,
                                args.workers,
                                os.path.join(tmp, "workers"),
                                batch_size=args.batch_size,
                            )
                        )
                    for job in jobs:
                        if os.path.exists(job["path"]):
                            os.remove(job["path"])

            for record in records:
                if record["split"] != split_name:
                    continue
                for asset_type, count in record["types"].items():
                    rows.append(
                        [
                            split_name,
                            record["bundle"],
                            asset_type,
                            count,
                            record["encrypted"],
                            record["input_bytes"],
                        ]
                    )
            os.remove(split_path)

    elapsed = time.time() - started
    by_type = collections.Counter()
    objects_total = 0
    for record in records:
        objects_total += record["objects"]
        for asset_type, count in record["types"].items():
            by_type[asset_type] += count
    exported_total = sum(r["exported"] for r in records)
    exported_bytes = sum(r["exported_bytes"] for r in records)
    error_records = [r for r in records if r["errors"]]
    encrypted_records = [r for r in records if r["encrypted"]]

    summary = {
        "source": os.path.basename(args.apks),
        "source_size": os.path.getsize(args.apks),
        "source_sha256": sha256_file(args.apks),
        "mode": args.mode,
        "splits": split_info,
        "bundles_seen": len(records),
        "bundles_encrypted": len(encrypted_records),
        "bundles_encrypted_decrypted": sum(1 for r in encrypted_records if not r["errors"]),
        "acTR_skipped_no_keys": skipped_acTR,
        "objects": objects_total,
        "object_types": dict(by_type.most_common()),
        "exported_files": exported_total,
        "exported_bytes": exported_bytes,
        "raw_files": raw_written,
        "raw_bytes": raw_bytes,
        "bundles_with_errors": len(error_records),
        "elapsed_seconds": round(elapsed, 1),
    }

    os.makedirs(outdir, exist_ok=True)
    with open(os.path.join(outdir, "summary.json"), "w", encoding="utf-8") as fh:
        json.dump({"summary": summary, "bundles": records}, fh, ensure_ascii=False, indent=1)
    with open(os.path.join(outdir, "manifest.csv"), "w", newline="", encoding="utf-8") as fh:
        writer = csv.writer(fh)
        writer.writerow(["split", "bundle", "asset_type", "count", "encrypted", "bundle_bytes"])
        writer.writerows(rows)
    with open(os.path.join(outdir, "index.csv"), "w", newline="", encoding="utf-8") as fh:
        writer = csv.writer(fh)
        writer.writerow(["split", "bundle", "path", "bytes"])
        for record in records:
            for rel_path, size in record.get("files", []):
                writer.writerow([record["split"], record["bundle"], rel_path, size])

    text_analysis = analyse_exports(export_dir, outdir)
    summary["text_analysis"] = {
        key: value for key, value in text_analysis.items() if key not in ("modules", "requires")
    }

    _mark(outdir, "extraction done", checkpoint=True)
    il2cpp_summary = {}

    if args.mode in ("full", "text") and not args.no_analyse:
        analysis_dir = os.path.join(outdir, "analysis")
        os.makedirs(analysis_dir, exist_ok=True)
        print("[analysis] configs / localization / graph / fts / archives", flush=True)
        _mark(outdir, "il2cpp start", checkpoint=True)
        print("[analysis] il2cpp metadata / strings", flush=True)
        il2cpp_stats = il2cpp.analyse(os.path.join(export_dir, "raw"), outdir)
        il2cpp_summary = {
            key: value
            for key, value in il2cpp_stats.items()
            if key not in ("top_namespaces", "native_libs", "metadata_files")
        }
        _mark(outdir, "il2cpp done", checkpoint=True)
        _mark(outdir, "configs start")
        configs_stats = analysis.convert_configs(export_dir, analysis_dir)
        try:
            gm_stats = gm_study.analyse(export_dir, analysis_dir)
            print(f"[analysis] gm: {gm_stats}", flush=True)
        except Exception as exc:  # a single bad file must not kill the run
            gm_stats = {"error": str(exc)[:200]}
            print(f"[analysis] gm study failed: {exc}", flush=True)
        # the GM toggle is applied to a COPY; the export is only ever read
        try:
            repo_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
            gm_out = os.path.join(repo_root, "experiments", "gm-build")
            patch_stats = gm_patch.apply(export_dir, gm_out)
            verified = gm_verify.run(os.path.join(gm_out, "patched"))
            report = gm_patch.write_report(gm_out, patch_stats, verified)
            print(
                f"[gm-toggle] patched +{patch_stats['added']}/-{patch_stats['removed']}, "
                f"verify {verified['passed']}/{verified['total']} -> {report}",
                flush=True,
            )
        except Exception as exc:
            repo_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
            gm_patch.write_failure_report(os.path.join(repo_root, "experiments", "gm-build"), str(exc)[:300])
            print(f"[gm-toggle] skipped: {exc}", flush=True)
        _mark(outdir, "configs done", checkpoint=True)
        l10n_stats = analysis.export_localization(export_dir, analysis_dir)
        _mark(outdir, "l10n done", checkpoint=True)
        graph_stats = analysis.build_graph(export_dir, analysis_dir)
        _mark(outdir, "graph done", checkpoint=True)
        fts_stats = analysis.build_fts(export_dir, analysis_dir)
        _mark(outdir, "fts done", checkpoint=True)
        dist_stats = analysis.split_bundles(export_dir, outdir)
        _mark(outdir, "archives done", checkpoint=True)
        print("[analysis] code study: classes / methods / configs / commands", flush=True)
        study_facts = code_study.study(export_dir, outdir)
        _mark(outdir, "study done", checkpoint=True)
        summary["analysis"] = {
            "config_tables": configs_stats["tables"],
            "config_failures": configs_stats["failures"],
            "languages": l10n_stats["languages"],
            "l10n_keys": l10n_stats["keys"],
            "graph": graph_stats,
            "fts": fts_stats,
            "archives": dist_stats,
            "study": {
                key: value
                for key, value in study_facts.items()
                if key not in ("top_bases", "top_method_owners", "proto_assets", "core_assets")
            },
            "il2cpp": il2cpp_summary,
        }
        print(
            f"[analysis] configs={configs_stats['tables']} l10n_langs={l10n_stats['languages']} "
            f"graph={graph_stats['nodes']}nodes/{graph_stats['edges']}edges "
            f"fts_chunks={fts_stats['chunks']} archives={len(dist_stats)}",
            flush=True,
        )

    with open(os.path.join(outdir, "errors.log"), "w", encoding="utf-8") as fh:
        for record in error_records:
            for error in record["errors"]:
                fh.write(f"{record['split']}\t{record['bundle']}\t{error}\n")

    lines = [
        "# Mnara.apks extraction",
        "",
        f"- source: `{summary['source']}` — {summary['source_size']:,} bytes",
        f"- mode: `{summary['mode']}`, workers: {args.workers}, elapsed: {elapsed:.0f}s",
        "- splits: "
        + ", ".join("%s (%d bundles)" % (s["name"], s["bundles"]) for s in split_info),
        f"- bundles processed: {summary['bundles_seen']:,} (ACTR: {summary['bundles_encrypted']:,})",
        f"- objects: {summary['objects']:,}",
        f"- exported files: {summary['exported_files']:,} ({exported_bytes / (1 << 20):.1f} MiB)",
        f"- raw (non-bundle) files: {raw_written:,} ({raw_bytes / (1 << 20):.1f} MiB)",
        f"- bundles with errors: {summary['bundles_with_errors']:,}",
        "",
        "## Object types",
        "",
        "| type | count |",
        "| --- | --- |",
    ]
    for asset_type, count in by_type.most_common(30):
        lines.append(f"| {asset_type} | {count:,} |")
    if summary.get("analysis"):
        block = summary["analysis"]
        lines += [
            "",
            "## Analysis",
            "",
            f"- config tables converted to JSON: {block['config_tables']:,}"
            f" (unparsed: {block['config_failures']:,})",
            f"- localization languages: {block['languages']:,} · keys: {block['l10n_keys']:,}",
            f"- lua graph: {block['graph']['nodes']:,} nodes · {block['graph']['edges']:,} edges"
            f" · cycles: {block['graph']['cycles']:,}",
            f"- search index chunks: {block['fts']['chunks']:,}"
            f" ({block['fts']['db_bytes'] / (1 << 20):.1f} MiB)",
            f"- code study: {block['study']['classes']:,} class ·"
            f" {block['study']['methods']:,} method ·"
            f" {block['study']['config_links']:,} config link ·"
            f" {block['study']['commands']:,} command",
            f"- wiring: {block['study']['wiring']['messages']:,} net message ·"
            f" {block['study']['wiring']['events']:,} event ·"
            f" {block['study']['wiring']['lifecycle_assets']:,} framework file ·"
            f" {block['study']['csharp']['resolved']:,}/{block['study']['csharp']['references']:,}"
            f" Lua→C# reference resolved",
            f"- il2cpp: {block['il2cpp'].get('types', 0):,} C# type ·"
            f" {block['il2cpp'].get('methods', 0):,} method ·"
            f" {block['il2cpp'].get('game_types', 0):,} game type ·"
            f" {block['il2cpp'].get('strings', 0):,} identifier"
            f" (v{block['il2cpp'].get('version', '?')})",
            "- download archives: "
            + ", ".join(f"`{name}.zip`" for name in sorted(block["archives"])),
        ]
    if error_records:
        lines += ["", "## First errors", "", "```"]
        for record in error_records[:15]:
            lines.append(f"{record['bundle']}: {record['errors'][0]}")
        lines.append("```")
    with open(os.path.join(outdir, "summary.md"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines) + "\n")

    print("\n".join(lines), flush=True)
    if key_error:
        return 3
    return 0


if __name__ == "__main__":
    sys.exit(main())
