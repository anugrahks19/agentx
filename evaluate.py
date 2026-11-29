"""Root-level convenience launcher for evaluate.py.

Allows running `python evaluate.py --seller veritas_seller.py --no-baseline` directly from `D:\\Agentx iitb`.
"""
import os
import runpy
import sys
from pathlib import Path

PROJECT_DIR = Path(__file__).resolve().parent / "ps2-selling-to-machines-no-rezolve" / "ps2-selling-to-machines"
os.chdir(PROJECT_DIR)
sys.path.insert(0, str(PROJECT_DIR))
runpy.run_path(str(PROJECT_DIR / "evaluate.py"), run_name="__main__")
