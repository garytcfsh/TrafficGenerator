# Traffic Generator

This project is a minimal Python client/server traffic generator for CSV-driven traffic patterns.

## Files
- `traffic_profile.csv`: input traffic pattern
- `client.py`: sends traffic according to the CSV profile
- `server.py`: receives traffic and prints per-second throughput
- `requirements.md`: project requirements

## CSV Format

CSV must include this header:

```csv
second,target_mbps
```

Rules:
- `second`: integer second index, starting from `1`
- `target_mbps`: target bandwidth in Mbps
- `target_mbps = -1`: unlimited traffic
- `target_mbps = 0`: no traffic for that second
- `target_mbps > 0`: limited to that Mbps value

Example:

```csv
second,target_mbps
1,30
2,40
3,50
4,60
5,-1
6,-1
7,-1
8,60
9,50
10,40
11,30
12,20
13,20
14,20
15,20
16,10
17,0
18,0
```

## Usage

### Server Parameters
- `--interface`: bind server listening interface/IP (default: `0.0.0.0`)
- `--port`: server listening TCP port (default: `5001`)

### Client Parameters
- `csv_path`: CSV profile path (required)
- `--host`: server IP/hostname (default: `127.0.0.1`)
- `--port`: server TCP port (default: `5001`)
- `--interface`: local outbound interface/IP for client (optional)
- `--loop`: repeat profile continuously (`true`/`false`, default: `false`)
- `--streams`: parallel TCP streams (default: `1`)

### Complete Example
Server (PC-A):
```bash
python server.py --interface 192.168.0.248 --port 65533
```

Client (PC-B):
```bash
python client.py .local/performance.csv --interface 192.168.0.67 --host 192.168.0.248 --port 65533 --loop true --streams 4
```

Press `Ctrl+C` to stop.

## Note
`--streams` (multiple streams) is not fully tested yet.