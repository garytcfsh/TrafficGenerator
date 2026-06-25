import argparse
import selectors
import socket
import time
from collections import defaultdict

DEFAULT_INTERFACE = "0.0.0.0"
DEFAULT_PORT = 5001
CHUNK = 1024 * 1024
SOCKET_BUFFER = 4 * 1024 * 1024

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
    sel = selectors.DefaultSelector()
    start = None
    last_reported = 0

    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        s.setsockopt(socket.SOL_SOCKET, socket.SO_RCVBUF, SOCKET_BUFFER)
        s.bind((args.interface, args.port))
        s.listen()
        s.setblocking(False)
        sel.register(s, selectors.EVENT_READ, data="listener")
        print(f"Listening on {args.interface}:{args.port} ...")

        try:
            while True:
                events = sel.select(timeout=0.2)
                now = time.perf_counter()

                for key, _ in events:
                    if key.data == "listener":
                        conn, addr = s.accept()
                        conn.setblocking(False)
                        sel.register(conn, selectors.EVENT_READ, data=addr)
                        print(f"Connected by {addr}")
                        continue

                    conn = key.fileobj
                    try:
                        data = conn.recv(CHUNK)
                    except ConnectionResetError:
                        data = b""

                    if not data:
                        addr = key.data
                        sel.unregister(conn)
                        conn.close()
                        print(f"Disconnected {addr}")
                        continue

                    if start is None:
                        start = now

                    sec = int(now - start) + 1
                    totals[sec] += len(data)

                if start is not None:
                    current_sec = int(now - start) + 1
                    while last_reported < current_sec - 1:
                        last_reported += 1
                        recv_bytes = totals.pop(last_reported, 0)
                        mbps = recv_bytes * 8 / 1_000_000
                        print(f"sec={last_reported:3d} recv={recv_bytes:12d} bytes ({mbps:8.2f} Mbps)")
        except KeyboardInterrupt:
            print("Stopping server ...")
        finally:
            if start is not None:
                now = time.perf_counter()
                current_sec = int(now - start) + 1
                while last_reported < current_sec:
                    last_reported += 1
                    recv_bytes = totals.pop(last_reported, 0)
                    mbps = recv_bytes * 8 / 1_000_000
                    print(f"sec={last_reported:3d} recv={recv_bytes:12d} bytes ({mbps:8.2f} Mbps)")

            for key in list(sel.get_map().values()):
                sock = key.fileobj
                try:
                    sel.unregister(sock)
                except Exception:
                    pass
                if sock is not s:
                    try:
                        sock.close()
                    except Exception:
                        pass

            sel.close()

if __name__ == "__main__":
    main()