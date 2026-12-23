"""Build local hashes of survey keys supplementary to previous_100.db."""
from pathlib import Path
import runpy

ROOT = Path(__file__).resolve().parents[1]
shop = runpy.run_path(str(ROOT / "scripts/124_shopping_survey.py"))
micro = shop["micro"]
INDEX = ROOT / "data/interim/ecml_previous.txt"


def main():
    screened = micro["screening"]()
    extra, used = screened[:2]
    for _, values, _ in shop["datasets"](screened):
        extra.update(values)
    used.update(micro["prior"]["digest"](k).hex() for k in extra)
    INDEX.write_text("\n".join(sorted(used))+"\n", encoding="ascii")
    print(len(used))


if __name__ == "__main__":
    main()
