"""Enumerate the pinned survey and cache lightweight public primary-source metadata.

Raw source text stays ignored. CSV generation is separate from evidence acquisition;
source-reported counts must not be described as downloaded payload verification.
"""

from __future__ import annotations
import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import hashlib
from html.parser import HTMLParser
import json
from pathlib import Path
import re
import urllib.request

REVISION = "ad1da4f2231df92b662d8d2bb040ed0c234f5cfa"


class Text(HTMLParser):
    def __init__(self):
        super().__init__()
        self.parts = []
        self.hidden = 0

    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style"):
            self.hidden += 1
        if tag in ("p", "div", "li", "h1", "h2", "h3", "br"):
            self.parts.append("\n")

    def handle_endtag(self, tag):
        if tag in ("script", "style"):
            self.hidden = max(0, self.hidden - 1)

    def handle_data(self, data):
        if not self.hidden:
            self.parts.append(data)


def enumerate_entries(root):
    entries = []
    for filename in ["README.md", "others/README.md"]:
        text = (root / filename).read_text()
        lines = text.splitlines()
        starts = [
            i
            for i, line in enumerate(lines)
            if line[:1].isalpha()
            and (re.search(r"\([^)]*(?:19|20)\d\d", line) or line.startswith("Michael, J."))
        ]
        # Only actual citations / non-paper dataset entries, not introductory prose.
        starts = [
            i for i in starts if "[[scholar]]" in "\n".join(lines[i : i + 5]) or "[[dataset]]" in lines[i]
        ]
        for n, i in enumerate(starts):
            block = "\n".join(lines[i : starts[n + 1] if n + 1 < len(starts) else len(lines)])
            links = re.findall(r"\[\[(dataset|paper)\]\]\(([^)]+)\)", block)
            row = {
                "entry_id": f"{'M' if filename == 'README.md' else 'O'}{sum(e['survey_file'] == filename for e in entries) + 1:03d}",
                "survey_file": filename,
                "survey_line": i + 1,
                "citation": lines[i].split("[[scholar]]")[0].strip(),
                "dataset_urls": [u for k, u in links if k == "dataset"],
                "paper_url": next((u for k, u in links if k == "paper"), "unknown"),
                "survey_reported_info": next(
                    (line for line in block.splitlines() if line.startswith("dataset info:")), "unknown"
                ),
            }
            entries.append(row)
    return entries


def fetch(row, cache):
    url = row["dataset_urls"][0] if row["dataset_urls"] else row["paper_url"]
    if url == "http://github.com/cwfid":
        url = "https://github.com/cwfid/dataset"
    if "github.com/" in url and "/tree/" not in url:
        repo = url.split("github.com/", 1)[1].strip("/")
        url = f"https://api.github.com/repos/{repo}/readme"
        accept = "application/vnd.github.raw+json"
    else:
        accept = "text/html,application/json"
    output = cache / (row["entry_id"] + ".txt")
    if output.exists():
        return {
            "entry_id": row["entry_id"],
            "url": url,
            "status": "cached",
            "sha256": hashlib.sha256(output.read_bytes()).hexdigest(),
        }
    try:
        req = urllib.request.Request(
            url, headers={"User-Agent": "AgriGuard dataset research audit", "Accept": accept}
        )
        with urllib.request.urlopen(req, timeout=35) as r:
            data = r.read(2_000_001)
            if len(data) > 2_000_000:
                return {"entry_id": row["entry_id"], "url": url, "status": "metadata over 2MB; not read"}
            content = data.decode("utf-8", errors="replace")
            if "window.INITIAL_STATE = " in content:
                state = json.JSONDecoder().raw_decode(content.split("window.INITIAL_STATE = ", 1)[1])[0]
                content = json.dumps(
                    state.get("dataset", {}).get("snapshot", {}), ensure_ascii=False, indent=2
                )
            elif "<html" in content.lower() or "<!doctype" in content.lower():
                parser = Text()
                parser.feed(content)
                content = "".join(parser.parts)
            output.write_text(content)
            return {
                "entry_id": row["entry_id"],
                "url": url,
                "resolved_url": r.url,
                "status": r.status,
                "sha256": hashlib.sha256(content.encode()).hexdigest(),
            }
    except Exception as exc:
        return {"entry_id": row["entry_id"], "url": url, "status": str(exc)}


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--fetch", action="store_true")
    a = p.parse_args()
    rows = enumerate_entries(Path("data/raw/weed-datasets-survey"))
    dest = Path("research/datasets")
    dest.mkdir(parents=True, exist_ok=True)
    (dest / "survey_entries.json").write_text(
        json.dumps({"revision": REVISION, "entries": rows}, ensure_ascii=False, indent=2)
    )
    if a.fetch:
        cache = Path("data/raw/agriguard_sources/survey")
        cache.mkdir(parents=True, exist_ok=True)
        with ThreadPoolExecutor(8) as pool:
            evidence = list(pool.map(lambda r: fetch(r, cache), rows))
        (dest / "source_checks.json").write_text(json.dumps(evidence, indent=2))
        for e in evidence:
            print(e["entry_id"], e["status"], flush=True)
        # The survey aggregate is a moving collection, not a static ten-field set.
        url = "https://weed-ai.sydney.edu.au/api/upload_list/"
        with urllib.request.urlopen(url, timeout=35) as response:
            members = json.loads(response.read(2_000_000))
        safe = [{key: row[key] for key in ("name", "upload_id", "upload_date")} for row in members]
        (dest / "current_collection.json").write_text(json.dumps(safe, indent=2))

        def member_check(member):
            url = "https://weed-ai.sydney.edu.au/api/upload_info/" + member["upload_id"]
            result = {"id": member["upload_id"], "url": url, "payload_verified": False}
            try:
                with urllib.request.urlopen(url, timeout=30) as response:
                    data = response.read(2_000_001)
                    result["http_status"] = response.status
                    if len(data) <= 2_000_000:
                        # Public metadata can include precise locations: never
                        # put its raw body in the checked-in source inventory.
                        private_cache = cache.parent / "weedai"
                        private_cache.mkdir(exist_ok=True)
                        (private_cache / (member["upload_id"] + ".json")).write_bytes(data)
                        result["metadata_sha256"] = hashlib.sha256(data).hexdigest()
                    else:
                        result["note"] = "Metadata exceeds bounded read;not cached"
            except Exception as exc:
                result["http_status"] = getattr(exc, "code", None)
                result["error"] = str(exc)
            result["checked_at_utc"] = datetime.now(timezone.utc).isoformat()
            return result

        with ThreadPoolExecutor(8) as pool:
            member_evidence = list(pool.map(member_check, safe))
        (dest / "collection_checks.json").write_text(json.dumps(member_evidence, indent=2))
    print("Survey entries:", len(rows))


if __name__ == "__main__":
    main()
