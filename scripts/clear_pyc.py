import os
import sys
from pathlib import Path
root = Path(__file__).resolve().parent.parent
count = 0
for p in root.rglob('__pycache__'):
    try:
        for child in p.rglob('*'):
            child.unlink()
        p.rmdir()
        count += 1
    except Exception:
        pass
for p in root.rglob('*.pyc'):
    try:
        p.unlink()
        count += 1
    except Exception:
        pass
print(f"Removed {count} cache files/dirs under {root}")
sys.exit(0)
