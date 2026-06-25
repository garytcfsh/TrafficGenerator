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

### Start the server
```bash
python server.py
```

Custom bind host/port:
```bash
python server.py --interface 0.0.0.0 --port 65533
```

### Run the client once
```bash
python client.py traffic_profile.csv
```

Connect to a remote server host/port:
```bash
python client.py traffic_profile.csv --host 192.168.1.10 --port 65533
```

Choose client outbound interface/IP:
```bash
python client.py traffic_profile.csv --interface 192.168.0.248 --host 192.168.0.10 --port 65533
```

### Run the client in loop mode
```bash
python client.py traffic_profile.csv --loop true
```

Loop mode with remote host/port:
```bash
python client.py traffic_profile.csv --host 192.168.1.10 --port 65533 --loop true
```

Loop mode with specific outbound interface:
```bash
python client.py traffic_profile.csv --interface 192.168.0.248 --host 192.168.0.10 --port 65533 --loop true
```

Stop loop mode with `Ctrl+C`.