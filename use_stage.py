"""Puts the dbt project of one stage of the course into this folder.

    python use_stage.py 4      the project as it is after stage 4

Use it when you want to go on from a known state. What you had is not lost:
it is moved into a folder called my-work-1, my-work-2 and so on.
"""

import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
PARTS = ["models", "seeds", "snapshots", "tests", "macros", "dbt_project.yml", "profiles.yml"]


def main(words):
    found = sorted((HERE / "stages").glob(f"{words[0]}-*")) if len(words) == 1 else []
    if len(found) != 1:
        print(__doc__)
        print("Stages:", ", ".join(path.name for path in sorted((HERE / "stages").iterdir())))
        return 1
    old = [HERE / part for part in PARTS if (HERE / part).exists()]
    if old:
        number = 1
        while (HERE / f"my-work-{number}").exists():
            number += 1
        for path in old:
            (HERE / f"my-work-{number}").mkdir(exist_ok=True)
            shutil.move(path, HERE / f"my-work-{number}" / path.name)
        print(f"Your project is now in my-work-{number}")
    shutil.copytree(found[0], HERE, dirs_exist_ok=True)
    print(f"This folder now holds {found[0].name}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
