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

### Run the client once
```bash
python client.py traffic_profile.csv
```

### Run the client in loop mode
```bash
python client.py traffic_profile.csv --loop true
```

Stop loop mode with `Ctrl+C`.