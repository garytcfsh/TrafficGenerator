import csv
import socket
import sys
import time
from pathlib import Path

HOST = "127.0.0.1"
PORT = 5001
CHUNK = 64 * 1024
MAX_SEND_SPIN = 0.0

def parse_target(value: str):
    v = value.strip().lower()
    if v in ("unlimited", "unlimit", "none", ""):
        return None
    return float(v)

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

def main():
    if len(sys.argv) != 2:
        print("Usage: python client.py traffic_profile.csv")
        sys.exit(1)

    csv_path = Path(sys.argv[1])
    profile = load_profile(csv_path)

    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.connect((HOST, PORT))
        print(f"Connected to {HOST}:{PORT}")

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

        sock.shutdown(socket.SHUT_WR)
        print("Done.")

if __name__ == "__main__":
    main()