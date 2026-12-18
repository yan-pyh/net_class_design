import logging
from config import BASE

(BASE / "logs").mkdir(exist_ok=True)


def make_log(name):
    log = logging.getLogger(name)
    log.setLevel(logging.INFO)
    handler = logging.FileHandler(BASE / "logs" / (name + ".log"), encoding="utf8")
    handler.setFormatter(logging.Formatter("%(asctime)s %(message)s"))
    log.addHandler(handler)
    return log


access = make_log("access")
errors = make_log("error")
