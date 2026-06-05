import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from app.loader import load_yesterday


if __name__ == '__main__':
    loaded = load_yesterday()
    print(f'Loaded rows: {loaded}')
