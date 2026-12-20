"""Build the sample archives the README uses. Run it once, then index examples/out."""

from __future__ import annotations

import os
import zipfile
import tarfile

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out")

CLAIMS = """claim_id,payer,service_date,billed
C-1001,Aetna,2026-11-20,4800.00
C-1002,Medicare,2026-01-15,1250.50
"""

NOTES = """Week 50 notes
- rerun the export
- check the payer list
"""

LONG = "\n".join(f"row {number},value {number * 7}" for number in range(1, 400))


def main() -> int:
    os.makedirs(OUT, exist_ok=True)

    with zipfile.ZipFile(os.path.join(OUT, "exports-week-50.zip"), "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("exports/claims.csv", CLAIMS)
        archive.writestr("exports/notes.txt", NOTES)
        archive.writestr("exports/long.csv", LONG)

    with zipfile.ZipFile(os.path.join(OUT, "exports-week-49.zip"), "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("exports/claims.csv", CLAIMS)
        archive.writestr("exports/readme.txt", "week 49 export\n")

    with tarfile.open(os.path.join(OUT, "archive-2026.tar.gz"), "w:gz") as archive:
        for name, text in (("backup/notes.txt", NOTES), ("backup/long.csv", LONG)):
            path = os.path.join(OUT, name)
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, "w", encoding="utf-8") as handle:
                handle.write(text)
            archive.add(path, arcname=name)

    print(f"wrote sample archives to {OUT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
