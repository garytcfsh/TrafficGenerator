import csv
import argparse
import socket
import threading
import time
from pathlib import Path

DEFAULT_HOST = "127.0.0.1"
DEFAULT_PORT = 5001
DEFAULT_INTERFACE = None
DEFAULT_STREAMS = 1
CHUNK = 1024 * 1024
SOCKET_BUFFER = 4 * 1024 * 1024
MAX_SEND_SPIN = 0.0


def parse_bool(value: str):
    v = value.strip().lower()
    if v in ("1", "true", "t", "yes", "y", "on"):
        return True
    if v in ("0", "false", "f", "no", "n", "off"):
        return False
    raise argparse.ArgumentTypeError(f"Invalid boolean value: {value}")

def parse_target(value: str):
    v = value.strip().lower()
    if v == "":
        return None
    mbps = float(v)
    if mbps == -1:
        return None
    if mbps < -1:
        raise ValueError("target_mbps must be -1 or >= 0")
    return mbps

def load_profile(csv_path):
    profile = []
    with open(csv_path, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            second = int(row["second"])
            target_mbps = parse_target(row["target_mbps"])
            profile.append((second, target_mbps))
    profile.sort(key=lambda x: x[0])
    return profile

def send_limited_bytes(sock, target_bytes, sec_start, sec_end):
    sent = 0
    payload = b"x" * CHUNK
    interval = max(sec_end - sec_start, 1e-9)

    while sent < target_bytes:
        now = time.perf_counter()
        if now >= sec_end:
            break

        # Pace writes within the second so data is not burst-queued all at once.
        elapsed = now - sec_start
        allowed = int(target_bytes * (elapsed / interval))
        budget = allowed - sent
        if budget <= 0:
            time.sleep(0.0005)
            continue

        remain_bytes = target_bytes - sent
        to_send = min(CHUNK, remain_bytes, budget)
        sock.sendall(payload[:to_send])
        sent += to_send

    return sent

def send_unlimited(sock, sec_end):
    sent = 0
    payload = b"x" * CHUNK
    while time.perf_counter() < sec_end:
        sock.sendall(payload)
        sent += len(payload)
        if MAX_SEND_SPIN > 0:
            time.sleep(MAX_SEND_SPIN)
    return sent


def send_interval(sock, sec_start, sec_end, target_bytes):
    if target_bytes is None:
        return send_unlimited(sock, sec_end)
    if target_bytes <= 0:
        return 0
    return send_limited_bytes(sock, target_bytes, sec_start, sec_end)


def worker_send(index, sock, sec_start, sec_end, target_bytes, results, errors):
    try:
        results[index] = send_interval(sock, sec_start, sec_end, target_bytes)
    except Exception as exc:
        errors[index] = exc


def create_connected_sockets(args):
    sockets = []
    for _ in range(args.streams):
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_SNDBUF, SOCKET_BUFFER)
        sock.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
        if args.interface:
            sock.bind((args.interface, 0))
        sock.connect((args.host, args.port))
        sockets.append(sock)
    return sockets


def run_profile_once(sockets, profile):
    test_start = time.perf_counter()
    stream_count = len(sockets)

    for sec, target_mbps in profile:
        sec_start = test_start + (sec - 1)
        sec_end = test_start + sec

        while time.perf_counter() < sec_start:
            time.sleep(0.0005)

        if target_mbps is None:
            mode = "unlimited"
            per_stream_targets = [None] * stream_count
        elif target_mbps <= 0:
            mode = "zero"
            per_stream_targets = [0] * stream_count
        else:
            mode = f"{target_mbps:.2f} Mbps"
            total_target_bytes = int(target_mbps * 1_000_000 / 8)
            base, remainder = divmod(total_target_bytes, stream_count)
            per_stream_targets = [base + (1 if i < remainder else 0) for i in range(stream_count)]

        results = [0] * stream_count
        errors = [None] * stream_count
        threads = []
        for i, sock in enumerate(sockets):
            t = threading.Thread(
                target=worker_send,
                args=(i, sock, sec_start, sec_end, per_stream_targets[i], results, errors),
            )
            t.start()
            threads.append(t)

        for t in threads:
            t.join()

        for err in errors:
            if err is not None:
                raise err

        sent = sum(results)
        actual_mbps = sent * 8 / 1_000_000
        print(
            f"sec={sec:3d} target={mode:>12} sent={sent:12d} bytes "
            f"actual={actual_mbps:8.2f} Mbps streams={stream_count}"
        )

def main():
    parser = argparse.ArgumentParser(
        description="Send traffic according to a CSV profile."
    )
    parser.add_argument("csv_path", type=Path, help="Path to traffic profile CSV")
    parser.add_argument(
        "--host",
        default=DEFAULT_HOST,
        help=f"Server host/IP. Default: {DEFAULT_HOST}",
    )
    parser.add_argument(
        "--port",
        type=int,
        default=DEFAULT_PORT,
        help=f"Server TCP port. Default: {DEFAULT_PORT}",
    )
    parser.add_argument(
        "--interface",
        default=DEFAULT_INTERFACE,
        help="Local source interface/IP for outbound traffic (optional)",
    )
    parser.add_argument(
        "--streams",
        type=int,
        default=DEFAULT_STREAMS,
        help=f"Parallel TCP streams. Default: {DEFAULT_STREAMS}",
    )
    parser.add_argument(
        "--loop",
        type=parse_bool,
        default=False,
        help="Whether to continuously repeat the CSV profile (true/false). Default: false",
    )
    args = parser.parse_args()
    if args.streams < 1:
        parser.error("--streams must be >= 1")

    profile = load_profile(args.csv_path)
    sockets = create_connected_sockets(args)
    try:
        if args.interface:
            print(f"Using local interface {args.interface}")
        print(f"Connected to {args.host}:{args.port} with streams={args.streams}")

        round_idx = 1
        while True:
            if args.loop:
                print(f"Starting round #{round_idx}")
            run_profile_once(sockets, profile)
            if not args.loop:
                break
            round_idx += 1

        print("Done.")
    finally:
        for sock in sockets:
            try:
                sock.shutdown(socket.SHUT_WR)
            except OSError:
                pass
            sock.close()

if __name__ == "__main__":
    main()