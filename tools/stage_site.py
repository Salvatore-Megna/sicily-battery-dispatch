"""Copy only the language selector and the two standalone dashboards to a new directory."""
import argparse
from hashlib import sha256
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
PAGES = ("index.html", "it/index.html", "en/index.html")


def stage(out):
    docs = ROOT / "docs"
    sources = [docs / name for name in PAGES]
    if docs.is_symlink() or any(
        p.is_symlink() or p.parent.is_symlink() or not p.is_file() for p in sources
    ):
        raise ValueError("Expected three regular HTML files")
    if out.resolve().is_relative_to(docs.resolve()):
        raise ValueError("Choose a directory outside docs")
    out.mkdir(parents=True, exist_ok=False)
    for name, src in zip(PAGES, sources, strict=True):
        dst = out / name
        dst.parent.mkdir(exist_ok=True)
        dst.write_bytes(src.read_bytes())
        print(sha256(dst.read_bytes()).hexdigest(), name)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path)
    stage(parser.parse_args().destination)
