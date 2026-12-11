# Sonoff

Chimera plugin for Sonoff and other Tasmota power switches

This is a plugin for the [Chimera observatory control system](https://github.com/astroufsc/chimera).

## Installation

```bash
pip install -U chimera_sonoff
```

Or install from source:

```bash
pip install -U git+https://github.com/astroufsc/chimera-sonoff.git
```

## Configuration Example

Add the following to your `chimera.config` file:


```yaml
instruments:
    - name: lamp
      type: SONOFF
      device: 192.168.0.254  # host or host:port of the Tasmota device
      output: 1              # relay number, for devices with more than one
      user: admin            # Tasmota web admin user, if WebPassword is set
      password: secret
      switch_timeout: 5      # seconds to wait for the device to answer
```

`SONOFF` implements chimera's `Switch` interface over Tasmota's HTTP command
API (`/cm?cmnd=POWER<n>`), so it works with any Tasmota firmware relay, not
only Sonoff hardware.



## Development

### Setup Development Environment

```bash
# Clone the repository
git clone https://github.com/astroufsc/chimera-sonoff.git
cd chimera-sonoff

# Install dependencies
uv sync

# Install pre-commit hooks
uv run pre-commit install --install-hooks
```

### Running Tests

```bash
uv run pytest
```

### Code Quality

This project uses:
- [Ruff](https://docs.astral.sh/ruff/) for linting and formatting
- [pre-commit](https://pre-commit.com/) for automated checks

```bash
# Run linter
uv run ruff check

# Run formatter
uv run ruff format

# Run all pre-commit hooks
uv run pre-commit run --all-files
```

## License

GPL-2.0-or-later

## Contact

For more information, contact us on chimera's discussion list:
https://groups.google.com/forum/#!forum/chimera-discuss

Bug reports and patches are welcome and can be sent over our GitHub page:
https://github.com/astroufsc/chimera-sonoff
