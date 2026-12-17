"""Label model inputs with one of the two models through its command-line client.

One call per input. Each result is written to its own JSON file as soon as it returns, so an interrupted
run resumes by skipping finished inputs. Every file records the client version, the sha256 of the prompt
and of the output schema, the reasoning effort, and timestamps.

The inputs are plain-text files, one per pull request, named <bug_id>.txt, with the title, body, and comments
of the pull request and of the issues that it closes. Inputs whose names start with C- also hold the code diff.

Examples, run from the root of the package:
  python scripts/run_models.py --client claude --ids data/candidates.csv \
      --inputs <input dir> --prompt prompts/label_prompt_v5.1.md \
      --schema prompts/label_schema_v5.1.json --effort high --out <output dir>/filtering
  python scripts/run_models.py --client codex --ids data/pilot_sample.csv --prefix C- \
      --inputs <input dir> --prompt prompts/symptom_opencode_v9.md \
      --schema prompts/symptom_opencode_v9.json --effort high --out <output dir>/symptom_open_coding
"""
import argparse
import csv
import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path

CLIENT = {"claude": "claude", "codex": "codex"}  # executables of the two clients, found on PATH
MODEL = {"claude": "claude-opus-5-5", "codex": "gpt-6-astra"}
CODEX_OVERRIDES = [
    "features.apps=false", "features.multi_agent=false", "features.goals=false",
    "features.personality=false", "features.memories=false", "features.hooks=false",
    "tool_suggest.discoverables=[]", "web_search=disabled", "project_doc_max_bytes=0",
]
TIMEOUT = 1800
RATE_LIMIT_WAITS = [300, 600, 900, 1800]  # seconds between retries after HTTP 429


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def version(binary):
    r = subprocess.run([str(binary), "--version"], capture_output=True, text=True, encoding="utf-8")
    return r.stdout.strip()


def call_claude(text, prompt, schema, effort, workdir, model_id, binary):
    cmd = [str(binary), "-p", "--safe-mode", "--system-prompt-file", str(prompt),
           "--tools", "", "--disallowedTools", "mcp__*", "--disable-slash-commands",
           "--model", model_id, "--effort", effort,
           "--output-format", "json", "--json-schema", schema.read_text(encoding="utf-8"),
           "--no-session-persistence"]
    r = subprocess.run(cmd, input=text, capture_output=True, text=True, encoding="utf-8",
                       cwd=workdir, timeout=TIMEOUT)
    raw = json.loads(r.stdout) if r.stdout.strip() else {"stderr": r.stderr[-2000:]}
    labels = raw.get("structured_output")
    # Pinned model: an answer written by any other model is invalid, and the input is run again.
    served = {k for k, v in (raw.get("modelUsage") or {}).items() if v.get("outputTokens", 0) > 0}
    if served - {model_id}:
        labels = None
    return raw, labels, raw.get("usage")


def call_codex(text, prompt, schema, effort, workdir, model_id, binary):
    last = Path(workdir) / "last_message.json"
    last.unlink(missing_ok=True)
    cmd = [str(binary), "exec", "-m", model_id, "-c", f"model_reasoning_effort={effort}",
           "--json", "--ephemeral", "--skip-git-repo-check", "-s", "read-only", "-C", str(workdir),
           "-c", f"model_instructions_file={prompt}", "--output-schema", str(schema),
           "-o", str(last)]
    for o in CODEX_OVERRIDES:
        cmd += ["-c", o]
    cmd.append("-")
    r = subprocess.run(cmd, input=text, capture_output=True, text=True, encoding="utf-8",
                       cwd=workdir, timeout=TIMEOUT)
    events = [json.loads(l) for l in r.stdout.splitlines() if l.startswith("{")]
    usage = next((e["usage"] for e in events if e.get("type") == "turn.completed"), None)
    labels = None
    if last.exists():
        try:
            labels = json.loads(last.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            labels = None
    # Single-turn check: anything besides one model reply (such as a command run, a file read, or a
    # search) invalidates the output, and the input is run again.
    items = [e["item"].get("type") for e in events if e.get("type") == "item.completed"]
    extra = [i for i in items if i not in ("agent_message", "reasoning", "error")]
    if extra or items.count("agent_message") != 1:
        labels = None
    return {"events": events, "stderr": r.stderr[-2000:], "item_types": items}, labels, usage


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--client", choices=["claude", "codex"], required=True)
    ap.add_argument("--ids", type=Path, required=True, help="CSV file with a bug_id column")
    ap.add_argument("--prefix", default="", help='prefix of the input files, "C-" for inputs with the code diff')
    ap.add_argument("--inputs", type=Path, required=True, help="directory with the model inputs")
    ap.add_argument("--prompt", type=Path, required=True)
    ap.add_argument("--schema", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True, help="output directory of this labeling step")
    ap.add_argument("--effort", default="high")
    ap.add_argument("--cli", type=Path, default=None, help="path of the client executable")
    ap.add_argument("--max-new", type=int, default=None, help="stop after this many new calls")
    args = ap.parse_args()

    with args.ids.open(encoding="utf-8-sig", newline="") as f:
        ids = [args.prefix + r["bug_id"] for r in csv.DictReader(f)]
    model_id = MODEL[args.client]
    out_dir = args.out / model_id
    out_dir.mkdir(parents=True, exist_ok=True)
    binary = args.cli or CLIENT[args.client]
    call = call_claude if args.client == "claude" else call_codex
    meta = {"model": model_id, "cli_version": version(binary),
            "cli_sha256": sha(shutil.which(str(binary)) or binary), "effort": args.effort,
            "prompt": args.prompt.name, "prompt_sha256": sha(args.prompt),
            "schema": args.schema.name, "schema_sha256": sha(args.schema)}
    prompt, schema = args.prompt.resolve(), args.schema.resolve()

    done = failed = 0
    with tempfile.TemporaryDirectory() as workdir:
        for sid in ids:
            out = out_dir / f"{sid}.json"
            if out.exists() and json.loads(out.read_text(encoding="utf-8")).get("labels"):
                continue
            if args.max_new is not None and done + failed >= args.max_new:
                break
            text = (args.inputs / f"{sid}.txt").read_text(encoding="utf-8")
            for wait in RATE_LIMIT_WAITS + [None]:
                started = now()
                try:
                    raw, labels, usage = call(text, prompt, schema, args.effort, workdir, model_id, binary)
                except subprocess.TimeoutExpired:
                    raw, labels, usage = {"error": "timeout"}, None, None
                # A 429 is a transient rate limit, so wait and retry the same input.
                if labels or wait is None or "429 too many requests" not in json.dumps(raw).lower():
                    break
                print(f"rate limited on {sid}; retrying in {wait} s", flush=True)
                time.sleep(wait)
            rec = dict(meta, sample_id=sid, started=started, finished=now(), labels=labels, usage=usage)
            out.write_text(json.dumps(rec, ensure_ascii=False, indent=1), encoding="utf-8")
            if labels:
                done += 1
            else:
                failed += 1
                print(f"FAILED {sid}", flush=True)
            print(f"{sid} done={done} failed={failed}", flush=True)
    left = sum(1 for sid in ids if not (out_dir / f"{sid}.json").exists())
    print(f"finished: labeled {done}, failed {failed}, listed {len(ids)}, remaining {left}")


if __name__ == "__main__":
    sys.exit(main())
