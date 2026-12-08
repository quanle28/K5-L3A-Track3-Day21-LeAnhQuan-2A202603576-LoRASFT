"""Read the supplied artifact folder anonymously; never alter its sharing settings."""
import json
import re
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

root = Path(__file__).resolve().parents[1]
url = "https://drive.google.com/drive/folders/1AovOazA2yl7w5R0uLqQkpgbdzrGe1F3Y"
record = {"url": url, "checked_at": datetime.now(timezone(timedelta(hours=7))).isoformat()}
try:
    request = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(request, timeout=30) as response:
        html = response.read().decode("utf-8", errors="replace")
        record.update(status=response.status, final_url=response.url)
    record["title"] = re.findall(r"<title>(.*?)</title>", html)
    record["expected_names_visible"] = {name: name in html for name in ("Lab21-LeAnhQuan", "adapters", "out", "results", "submission")}
    record["anonymous_folder_visible"] = "Lab21-LeAnhQuan" in html and all(name in html for name in ("adapters", "out"))
except Exception as error:
    record.update(anonymous_folder_visible=False, error=str(error))
(root / "results" / "drive_link_check.json").write_text(json.dumps(record, indent=1), encoding="utf-8")
print(json.dumps(record, indent=1))
