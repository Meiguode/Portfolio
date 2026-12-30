import argparse
import json
from pathlib import Path

try:
    import yaml
except ImportError:
    yaml = None


def load_site_config(path: Path) -> dict:
    raw = path.read_text()
    if yaml is not None:
        return yaml.safe_load(raw)
    # Minimal flat-key fallback if PyYAML is absent
    data = {}
    section = None
    for line in raw.splitlines():
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        if not line.startswith(" ") and line.rstrip().endswith(":"):
            section = line.rstrip(":")
            data[section] = {}
        elif section and ":" in line:
            k, v = [x.strip() for x in line.strip().split(":", 1)]
            data[section][k] = v.strip('"').strip("'")
    return data


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", type=Path, required=True)
    args = ap.parse_args()
    cfg = load_site_config(args.config)
    print(json.dumps(cfg, indent=2))


if __name__ == "__main__":
    main()
