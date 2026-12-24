"""Run the repository preview without installing the Python package."""
from pathlib import Path
import sys

if __name__ == "__main__":
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))
    from mcdev.cli import main
    raise SystemExit(main())
