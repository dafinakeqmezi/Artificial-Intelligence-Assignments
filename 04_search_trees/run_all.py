"""Ndërton të tri pemët e kërkimit dhe i ruan rezultatet në output/."""
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
for script in ("eight_puzzle.py", "missionaries_cannibals.py", "rotating_workforce.py"):
    subprocess.run([sys.executable, str(HERE / script)], check=True, cwd=HERE)
    print()
