"""RFLoadLibrary : charge navigateur avec dashboard live pour des tests Robot Framework."""
import argparse
from .web.server import serve

__version__ = "0.3.0"

def parse_plan(plan, users, duration):
    """'2:10,5:10' -> [[2, 10.0], [5, 10.0]] ; sinon un seul palier users/duration."""
    if not plan:
        return [[users, duration]]
    return [[int(u), float(m)] for u, m in (p.split(":") for p in plan.split(","))]

class RFLoadLibrary:
    ROBOT_LIBRARY_SCOPE = "GLOBAL"
    ROBOT_LIBRARY_VERSION = __version__

    def run_load_test(self, test: str, users: int = 1, duration: float = 1, plan: str = "",
                      rate: float = 1, port: int = 8089, open_browser: bool = True,
                      max_error_rate: float = 0, autostart: bool = False,
                      headless: bool = True, language: str = "en"):
        """Exécute ``test`` en parallèle avec le dashboard sur localhost.

        ``autostart=False`` : les paliers restent modifiables, clic sur Start pour lancer,
        puis bouton Quitter pour terminer le keyword.

        ``duration`` en minutes. ``plan`` (users:minutes) remplace users et duration.
        Échoue si le % d'erreur dépasse ``max_error_rate``.
        """
        passed, failed = serve(test, parse_plan(plan, users, duration), rate, port,
                               autostart=autostart, open_browser=open_browser,
                               keep_open=not autostart, headless=headless, lang=language)
        total = passed + failed
        if not total:
            raise AssertionError("Aucune itération exécutée")
        error_rate = 100 * failed / total
        if error_rate > max_error_rate:
            raise AssertionError(f"{failed}/{total} runs en échec ({error_rate:.1f} %)")
        return {"passed": passed, "failed": failed, "error_rate": error_rate}

def main():
    ap = argparse.ArgumentParser(prog="rfload", description="Dashboard de charge Robot Framework")
    ap.add_argument("test", help="fichier .robot, relatif au dossier courant")
    ap.add_argument("-u", "--users", type=int, default=1)
    ap.add_argument("-t", "--duration", type=float, default=10, help="minutes")
    ap.add_argument("--plan", default="", help="ex : 2:10,5:10,10:10")
    ap.add_argument("-r", "--rate", type=float, default=1)
    ap.add_argument("--port", type=int, default=8089)
    ap.add_argument("--autostart", action="store_true", help="démarrer sans cliquer sur Start")
    ap.add_argument("--no-browser", action="store_true")
    ap.add_argument("--lang", default="en", choices=["en", "fr", "es", "de"])
    a = ap.parse_args()
    serve(a.test, parse_plan(a.plan, a.users, a.duration), a.rate, a.port,
          autostart=a.autostart, open_browser=not a.no_browser, lang=a.lang)
