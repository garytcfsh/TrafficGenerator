import socket
import time
from collections import defaultdict

HOST = "0.0.0.0"
PORT = 5001
CHUNK = 64 * 1024

def main():
    totals = defaultdict(int)

    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        s.bind((HOST, PORT))
        s.listen(1)
        print(f"Listening on {HOST}:{PORT} ...")

        conn, addr = s.accept()
        with conn:
            print("Connected by", addr)
            start = time.perf_counter()
            last_bucket = 0

            while True:
                data = conn.recv(CHUNK)
                if not data:
                    break

                now = time.perf_counter()
                sec = int(now - start) + 1
                totals[sec] += len(data)

                if sec != last_bucket:
                    if last_bucket > 0:
                        mbps = totals[last_bucket] * 8 / 1_000_000
                        print(f"sec={last_bucket:3d} recv={totals[last_bucket]:12d} bytes ({mbps:8.2f} Mbps)")
                    last_bucket = sec

            if last_bucket > 0:
                mbps = totals[last_bucket] * 8 / 1_000_000
                print(f"sec={last_bucket:3d} recv={totals[last_bucket]:12d} bytes ({mbps:8.2f} Mbps)")

if __name__ == "__main__":
    main()