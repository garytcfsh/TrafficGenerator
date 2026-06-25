# Traffic Generator

This project is a minimal Python client/server traffic generator for CSV-driven traffic patterns.

## Files
- `traffic_profile.csv`: input traffic pattern
- `client.py`: sends traffic according to the CSV profile
- `server.py`: receives traffic and prints per-second throughput
- `requirements.md`: project requirements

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