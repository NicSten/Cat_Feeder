# Cat Feeder

Automatic microchip cat feeder: ESP32, USB-C 5 V, 1/32-cup portions, 3D-printed body (no supports), and a 134.2 kHz FDX-B RFID lid lock.

| Folder | Contents |
|---|---|
| `mechanical/` | Parametric CadQuery model (`source/feeder.py`, `build.py`, `render.py`) and the full mechanical design notes |
| `electronics/` | Wiring diagram (CF-E-001) and placement drawing (CF-E-002), plus the scripts that generate them |
| `firmware/feeder/` | ESP32 starter firmware (PlatformIO) |
| `software/` | Browser app, local cloud-service prototype, device protocol, push outbox and simulator |
| `docs/` | Project status (`PROJECT_STATUS.md`) and the electronics build manual |

Generated outputs (STL/STEP/renders) are not committed; rebuild them with `python3 mechanical/source/build.py out`.

Development setup, test commands, current software scope and remaining work are
documented in [the repository handoff](docs/DEVELOPMENT_HANDOFF.md). GitHub is
the source of truth; software development does not require an AI chat history.

Try the [self-contained app demo](software/demo/README.md) without installing a
server or connecting a physical feeder.
