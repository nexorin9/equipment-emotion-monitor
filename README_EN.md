# Equipment Emotion Index Monitoring System

Medical Equipment Emotion Index Monitoring System — uses EWMA control charts to establish normal fluctuation baselines for time-series data from infusion pumps, monitors, and anesthesia machines, predicts and pushes warnings N minutes before equipment enters an abnormal state, and displays "Equipment Emotion Index" and precursor signals of "impending alarm" on the nurse station large screen.

## Core Features

- **EWMA Control Chart Engine**: Establishes normal fluctuation baselines for equipment, detects abnormal drifts
- **Precursor Feature Detection**: Issues warnings before equipment actually alarms
- **Real-time Push**: WebSocket real-time push of warnings to nurse station large screen and CLI tools
- **Equipment Emotion Index**: Maps EWMA drift degree to a 0-100 emotion index

## Tech Stack

- **Python**: Core engine (data adapter, EWMA baseline, precursor detection, push)
- **TypeScript/Node.js**: CLI management tool + Web visualization large screen

## Quick Start

### Environment Requirements

- Python 3.9+
- Node.js 18+
- npm or yarn

### Installation

```bash
# Clone the project
git clone <repo>
cd equipment-emotion-monitor

# Python dependencies
pip install -r requirements.txt

# Node.js dependencies
cd src/ts/cli && npm install
cd src/ts/web && npm install
```

### Startup

```bash
# Start Python engine
python src/python/core_engine/run_engine.py

# Start Web large screen (another terminal)
cd src/ts/web && npm start

# Use CLI to view device status
cd src/ts/cli && npm start list
```

## Project Structure

```
equipment-emotion-monitor/
├── data/                    # Data directory
├── templates/               # Templates directory
├── src/
│   ├── python/              # Python core engine
│   │   ├── data_simulator/ # Equipment time-series data simulator
│   │   ├── data_adapter/   # Multi-source data access adapter
│   │   ├── ewma_engine/    # EWMA control chart engine
│   │   ├── precursor_detector/  # Precursor feature detection engine
│   │   ├── push_server/    # WebSocket push server
│   │   └── core_engine/     # Core engine main program
│   └── ts/                  # TypeScript/Node.js
│       ├── cli/             # CLI management tool
│       └── web/             # Web visualization large screen
├── config/                  # Configuration files
├── scripts/                 # Scripts
├── tests/                   # Tests
└── docs/                    # Documentation
```

## Configuration

Configuration files are located in the `config/` directory:

- `engine_config.yaml`: Engine configuration
- `ewma_params.json`: EWMA parameters configuration
- `data_sources.yaml`: Data source configuration
- `websocket_server.yaml`: WebSocket server configuration

## CLI Commands

```bash
# List devices
npm start list

# View device status
npm start status <device_id>

# View alert list
npm start alerts

# Configuration management
npm start config show
npm start config set <key> <value>
```

## Web Large Screen

After starting the Web service, access:

- Dashboard: `http://localhost:3000/dashboard`
- Alert Center: `http://localhost:3000/alerts`
- Device Details: `http://localhost:3000/device/:id`

## Development

```bash
# Run tests
pytest tests/

# Run Python tests
python -m pytest src/python/

# Lint
pylint src/python/
```

## License

MIT

---

## Support the Author

If you find this project helpful, feel free to buy me a coffee! ☕

![Buy Me a Coffee](buymeacoffee.png)

**Buy me a coffee (crypto)**

| Chain | Address |
|-------|---------|
| BTC | `bc1qc0f5tv577z7yt59tw8sqaq3tey98xehy32frzd` |
| ETH / USDT | `0x3b7b6c47491e4778157f0756102f134d05070704` |
| SOL | `6Xuk373zc6x6XWcAAuqvbWW92zabJdCmN3CSwpsVM6sd` |
