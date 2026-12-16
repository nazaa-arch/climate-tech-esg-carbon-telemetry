"""Allow execution via `python -m esg_telemetry`."""

from .cli import main

if __name__ == "__main__":
    raise SystemExit(main())
