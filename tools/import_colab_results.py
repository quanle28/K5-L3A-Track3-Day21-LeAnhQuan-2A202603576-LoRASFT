"""Import one Colab result ZIP, preserving the independent Windows run and its weights."""
import hashlib
import json
import shutil
import sys
import zipfile
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def checked_move(source, target):
    source, target = source.resolve(), target.resolve()
    if not source.is_relative_to(ROOT) or not target.is_relative_to(ROOT):
        raise ValueError("Move must remain inside the lab workspace")
    if target.exists():
        raise FileExistsError(target)
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.move(str(source), str(target))


def main():
    incoming = Path(sys.argv[1]).resolve()
    backup = ROOT / "out" / "windows-run"
    if backup.exists():
        raise SystemExit("Previous run already archived; inspect before importing again")
    with zipfile.ZipFile(incoming) as archive:
        if archive.testzip() is not None:
            raise ValueError("Corrupt ZIP")
        members = []
        for member in archive.infolist():
            target = (ROOT / member.filename).resolve()
            if not target.is_relative_to(ROOT) or not (
                member.filename.startswith(("results/", "submission/")) or member.filename == "TEAM.md"
            ):
                raise ValueError("Unexpected ZIP member: " + member.filename)
            members.append((member, target))
        for required in ("results/compare.json", "results/export.json", "results/train_meta.json", "results/integrity_check.json"):
            json.loads(archive.read(required))
        backup.mkdir(parents=True)
        checked_move(ROOT / "results", backup / "results")
        shutil.copytree(ROOT / "submission", backup / "submission")
        shutil.copy2(ROOT / "TEAM.md", backup / "TEAM.md")
        if (ROOT / "adapters" / "n21-lora").exists():
            checked_move(ROOT / "adapters" / "n21-lora", backup / "adapters" / "n21-lora")
        for gguf in (ROOT / "out").glob("n21-*.gguf"):
            checked_move(gguf, backup / "out" / gguf.name)
        for member, target in members:
            if not member.is_dir():
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(archive.read(member))
    raw_copy = ROOT / "out" / "colab-import" / incoming.name
    raw_copy.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(incoming, raw_copy)
    record = {
        "source": incoming.name, "source_zip_sha256": hashlib.sha256(incoming.read_bytes()).hexdigest(),
        "imported_at": datetime.now(timezone(timedelta(hours=7))).isoformat(),
        "primary_run": "Colab Tesla T4; original trial JSON and metrics preserved",
        "windows_run": "out/windows-run (separate run; export stopped on Windows text encoding)",
        "large_artifacts": "Colab Drive backup; not present locally and not replaced by Windows weights",
    }
    (ROOT / "results" / "colab_import.json").write_text(json.dumps(record, indent=1), encoding="utf-8")
    print(json.dumps(record, indent=1))


if __name__ == "__main__":
    main()
