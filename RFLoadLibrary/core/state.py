"""État partagé du run. Ne dépend d'aucun autre module."""
import threading
from pathlib import Path

PKG = Path(__file__).resolve().parent.parent  # racine du package

BASE = Path.cwd().resolve()  # le projet de l'utilisateur

stop, kill, lock = threading.Event(), threading.Event(), threading.Lock()

S = {"running": False, "test": "", "users": 0, "duration": 0, "plan": [], "target": 0, "history": [], "start": 0, "end": 0,
     "passed": 0, "failed": 0, "vus": {}}

RUN = BASE / "rapports"

DATA = {"tests": {}, "errors": {}, "iters": [], "tree": {}}

quit_event = threading.Event()

CFG = {"test": "", "plan": [], "rate": 1}
