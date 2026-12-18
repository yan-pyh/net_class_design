import csv
import multiprocessing as mp
from concurrent.futures import ThreadPoolExecutor
from http.client import HTTPConnection, HTTPException
from statistics import mean, median
from time import perf_counter
from config import BASE
from server.tcp_server import serve

DOCS = BASE / "docs"
DOCS.mkdir(exist_ok=True)
TOTAL = 1000
EXPECTED = (BASE / "www/site1/index.html").read_bytes()


def trial(port, clients, keep):
    def visit(count):
        conn = HTTPConnection("127.0.0.1", port, timeout=10)
        samples = []
        try:
            for _ in range(count):
                start = perf_counter()
                try:
                    conn.request("GET", "/", headers={"Connection": "keep-alive" if keep else "close"})
                    res = conn.getresponse()
                    if res.read() == EXPECTED and res.status == 200:
                        samples.append((perf_counter() - start) * 1000)
                except (OSError, HTTPException):
                    conn.close()
        finally:
            conn.close()
        return samples

    start = perf_counter()
    with ThreadPoolExecutor(clients) as pool:
        times = sorted(t for batch in pool.map(visit, [TOTAL // clients] * clients) for t in batch)
    qps = len(times) / (perf_counter() - start)
    return [qps, mean(times), times[(95 * len(times) - 1) // 100],
            (TOTAL - len(times)) * 100 / TOTAL, qps * len(EXPECTED) / 1048576]


def run():
    rows = []
    for workers in (16, 4, 32):
        ready, stop = mp.Queue(), mp.Event()
        server = mp.Process(target=serve, args=("127.0.0.1", 0, workers, ready.put, stop))
        server.start()
        try:
            port = ready.get(timeout=5)
            for clients in ([1, 10, 50, 100] if workers == 16 else [50]):
                for keep in (False, True):
                    for repeat in range(1, 4):
                        rows.append([workers, clients, int(keep), repeat, *trial(port, clients, keep)])
                    print(workers, clients, keep, round(median(r[4] for r in rows[-3:])), flush=True)
        finally:
            stop.set()
            server.join()
    with (DOCS / "results.csv").open("w") as f:
        writer = csv.writer(f)
        writer.writerow("workers,clients,keep,run,qps,avg_ms,p95_ms,fail_pct,MiB_s".split(","))
        writer.writerows(rows)
    table = ["|线程|并发|复用|QPS|平均 ms|P95 ms|失败 %|正文 MiB/s|", "|---:" * 8 + "|"]
    chart = ["```text", "每格约 100 次成功请求/秒"]
    for i in range(0, len(rows), 3):
        values = [median(x) for x in list(zip(*rows[i:i+3]))[4:]]
        w, n, k = rows[i][:3]
        label = "开" if k else "关"
        table.append(f"|{w}|{n}|{label}|" + "".join(f"{x:.2f}|" for x in values))
        if w == 16:
            chart.append(f"{n:3} {label} " + "█" * round(values[0] / 100) + f" {values[0]:.0f}")
    (DOCS / "metrics.md").write_text("\n".join(["# 本机实测", "", *table, "", *chart, "```", ""]))


if __name__ == "__main__":
    run()
