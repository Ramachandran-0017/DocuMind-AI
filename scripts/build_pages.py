"""Assemble a standalone copy of the browser workspace for static hosting."""

from pathlib import Path
from shutil import copyfile

ROOT = Path(__file__).resolve().parents[1]


def build():
    output = ROOT / "_site"
    files = [
        ROOT / "index.html",
        ROOT / "local.html",
        ROOT / "browser/site.css",
        ROOT / "docs/index.html",
        *(ROOT / "workspace").glob("*.js"),
        *(ROOT / "workspace").glob("*.txt"),
        ROOT / "workspace/inter.woff2",
        ROOT / "workspace/eng.traineddata.gz",
    ]
    for source in files:
        dest = output / source.relative_to(ROOT)
        if source.resolve() != source or dest.resolve() != dest or not source.stat().st_size:
            raise ValueError(f"Invalid public file: {source.name}")
        dest.parent.mkdir(exist_ok=True, parents=True)
        copyfile(source, dest)
    print(f"Copied {len(files)} browser workspace files to {output}")


if __name__ == "__main__":
    build()
