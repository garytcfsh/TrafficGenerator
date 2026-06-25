import csv
import argparse
import socket
import time
from pathlib import Path

DEFAULT_HOST = "127.0.0.1"
DEFAULT_PORT = 5001
DEFAULT_INTERFACE = None
CHUNK = 64 * 1024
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

def send_limited(sock, target_mbps, sec_start, sec_end):
    target_bytes = int(target_mbps * 1_000_000 / 8)
    sent = 0
    payload = b"x" * CHUNK

    while sent < target_bytes:
        now = time.perf_counter()
        if now >= sec_end:
            break

        remain_bytes = target_bytes - sent
        to_send = min(CHUNK, remain_bytes)
        sock.sendall(payload[:to_send])
        sent += to_send

        elapsed = now - sec_start
        if elapsed > 0:
            expected_sent = int(target_bytes * elapsed)
            if sent > expected_sent:
                time.sleep(0.001)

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


def run_profile_once(sock, profile):
    test_start = time.perf_counter()

    for sec, target_mbps in profile:
        sec_start = test_start + (sec - 1)
        sec_end = test_start + sec

        while time.perf_counter() < sec_start:
            time.sleep(0.0005)

        if target_mbps is None:
            sent = send_unlimited(sock, sec_end)
            mode = "unlimited"
            actual_mbps = sent * 8 / 1_000_000
        elif target_mbps <= 0:
            sent = 0
            mode = "zero"
            actual_mbps = 0.0
            while time.perf_counter() < sec_end:
                time.sleep(0.001)
        else:
            sent = send_limited(sock, target_mbps, sec_start, sec_end)
            mode = f"{target_mbps:.2f} Mbps"
            actual_mbps = sent * 8 / 1_000_000

        print(f"sec={sec:3d} target={mode:>12} sent={sent:12d} bytes actual={actual_mbps:8.2f} Mbps")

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
        "--loop",
        type=parse_bool,
        default=False,
        help="Whether to continuously repeat the CSV profile (true/false). Default: false",
    )
    args = parser.parse_args()

    profile = load_profile(args.csv_path)

    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        if args.interface:
            sock.bind((args.interface, 0))
            print(f"Using local interface {args.interface}")
        sock.connect((args.host, args.port))
        print(f"Connected to {args.host}:{args.port}")

        round_idx = 1
        while True:
            if args.loop:
                print(f"Starting round #{round_idx}")
            run_profile_once(sock, profile)
            if not args.loop:
                break
            round_idx += 1

        sock.shutdown(socket.SHUT_WR)
        print("Done.")

if __name__ == "__main__":
    main()