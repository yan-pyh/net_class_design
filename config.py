from pathlib import Path

BASE = Path(__file__).resolve().parent
HOST, PORT = "127.0.0.1", 8080
WORKERS, PENDING = 16, 128
TIMEOUT, MAX_REQUESTS = 5, 100
HEADER_LIMIT, BODY_LIMIT = 16384, 1024 * 1024
SITES = {name: BASE / "www" / site
         for site in ("site1", "site2")
         for name in (site + ".test", site + ".localhost")}
