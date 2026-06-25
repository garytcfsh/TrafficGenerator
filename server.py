import argparse
import socket
import time
from collections import defaultdict

DEFAULT_INTERFACE = "0.0.0.0"
DEFAULT_PORT = 5001
CHUNK = 64 * 1024

def main():
    parser = argparse.ArgumentParser(
        description="Receive traffic and print per-second throughput."
    )
    parser.add_argument(
        "--interface",
        default=DEFAULT_INTERFACE,
        help=f"Bind interface/IP. Default: {DEFAULT_INTERFACE}",
    )
    parser.add_argument(
        "--port",
        type=int,
        default=DEFAULT_PORT,
        help=f"Bind TCP port. Default: {DEFAULT_PORT}",
    )
    args = parser.parse_args()

    totals = defaultdict(int)

    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        s.bind((args.interface, args.port))
        s.listen(1)
        print(f"Listening on {args.interface}:{args.port} ...")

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