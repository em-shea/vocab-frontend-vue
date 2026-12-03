"""Minimal PixelLab v2 client. Reads PIXELLAB_API_KEY from tools/sprites/.env.

Field names follow https://api.pixellab.ai/v2/openapi.json. Every paid call is
logged to output/spend.jsonl with the `usage` the API reports, so the running
total survives between runs.
"""
import base64
import io
import json
import os
import sys
import time
from pathlib import Path

import requests
from PIL import Image

HERE = Path(__file__).resolve().parent
BASE = "https://api.pixellab.ai/v2"
SPEND_LOG = HERE / "output" / "spend.jsonl"


def _key():
    key = os.environ.get("PIXELLAB_API_KEY")
    if not key:
        for line in (HERE / ".env").read_text().splitlines():
            if line.startswith("PIXELLAB_API_KEY="):
                key = line.split("=", 1)[1].strip().strip('"').strip("'")
    if not key:
        sys.exit("PIXELLAB_API_KEY not found in tools/sprites/.env")
    return key


def _headers():
    return {"Authorization": f"Bearer {_key()}"}


def _check(r):
    if r.status_code >= 400:
        # The body is the API's error message; it never echoes the key.
        sys.exit(f"HTTP {r.status_code} {r.request.method} {r.url}\n{r.text[:2000]}")
    return r.json()


def get(path):
    return _check(requests.get(BASE + path, headers=_headers(), timeout=60))


def post(path, body):
    return _check(requests.post(BASE + path, headers=_headers(), json=body, timeout=300))


def balance():
    return get("/balance")


def spent_so_far():
    if not SPEND_LOG.exists():
        return 0.0
    total = 0.0
    for line in SPEND_LOG.read_text().splitlines():
        total += json.loads(line).get("generations") or 0
    return total


def log_spend(endpoint, usage, note=""):
    SPEND_LOG.parent.mkdir(exist_ok=True)
    gens = (usage or {}).get("generations")
    with SPEND_LOG.open("a") as f:
        f.write(json.dumps({"t": time.time(), "endpoint": endpoint, "generations": gens,
                            "usage": usage, "note": note}) + "\n")
    return gens


def guard(estimate):
    """Check the account can cover a call; return generations used so far.

    No session cap (dropped 1 Dec at the user's request): the running total
    callers print is the account's, used out of the plan's monthly allowance.
    Each paid call is still quoted to the user and approved before it runs.
    """
    sub = balance()["subscription"]
    left, total = sub["generations"], sub["total"]
    if estimate > left:
        sys.exit(f"Only {left} of {total} generations left; this needs about {estimate}.")
    return total - left


JOB_LOG = SPEND_LOG.parent / "jobs.jsonl"


def poll(job_id, every=6, timeout=900):
    """Wait for a background job. The id is logged first, so a paid job whose
    polling dies can be fetched later with fetch_job(); network errors retry."""
    with JOB_LOG.open("a") as f:
        f.write(json.dumps({"t": time.time(), "job": job_id}) + "\n")
    print(f"  job {job_id} (logged to {JOB_LOG.name})", flush=True)
    t0 = time.time()
    while True:
        try:
            job = get(f"/background-jobs/{job_id}")
        except requests.exceptions.RequestException as e:
            if time.time() - t0 > timeout:
                raise
            print(f"  network error, retrying: {type(e).__name__}", flush=True)
            time.sleep(every * 2)
            continue
        status = job.get("status")
        if status == "completed":
            return job
        if status == "failed":
            sys.exit(f"Job {job_id} failed: {json.dumps(job.get('last_response'))[:2000]}")
        lr = job.get("last_response") or {}
        print(f"  {status} queue={lr.get('queue_position')} wait~{lr.get('estimated_wait_seconds')}s "
              f"({int(time.time() - t0)}s)", flush=True)
        if time.time() - t0 > timeout:
            sys.exit(f"Job {job_id} still processing after {timeout}s")
        time.sleep(every)


def b64image(img):
    buf = io.BytesIO()
    img.save(buf, "PNG")
    return {"type": "base64", "base64": base64.b64encode(buf.getvalue()).decode(), "format": "png"}


def decode_image(obj):
    """Base64Image dict (or a bare base64 string) -> PIL RGBA."""
    data = obj["base64"] if isinstance(obj, dict) else obj
    if data.startswith("data:"):
        data = data.split(",", 1)[1]
    return Image.open(io.BytesIO(base64.b64decode(data))).convert("RGBA")


if __name__ == "__main__":
    b = balance()
    s = b["subscription"]
    print(f"Subscription: {s.get('status')} plan={s.get('plan')} "
          f"generations {s['generations']}/{s['total']}; credits ${b['credits']['usd']:.2f}")
    print(f"Logged spend this session: {spent_so_far()} generations")
