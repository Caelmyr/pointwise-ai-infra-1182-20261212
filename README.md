# GlassDesk

## Local Python 3.11 checks
```bash
PYTHONPATH=src python3 -m unittest discover -s tests -p 'test_*.py' -v
PYTHONPATH=src python3 -m glassdesk --log :memory: demo
PYTHONPATH=src python3 -m glassdesk fault-replay --count 12
PYTHONPATH=src python3 -m glassdesk bench --glasses 12
```

GlassDesk is a Python 3.11 optical workshop desk. It records a set of cuts ordered for one engraved glass, logs repeated readings from a camera seat and delivers machine-readable impressions. The commissioning run uses a straight scale, produces a plate and reads back the delivered specimen.

```bash
PYTHONPATH=src python3 -m glassdesk --log workshop.sqlite call book @examples/register.json
PYTHONPATH=src python3 -m glassdesk --log workshop.sqlite serve --port 24060
python3 -I script/rerun.py
```

CLI requests are JSON literals, `@file`, or `-` for standard input. HTTP accepts JSON at `POST /work/<operation>`. `GET /work` lists the commands and `GET /healthz` reports readiness. [Work orders](docs/WORK.md) describes the sample and physical readers. [Archive](docs/DESIGN.md) describes the records and their owners.

## Docker Compose

```bash
docker compose up --build
```

The app keeps its SQLite journal on a volume and exposes the desk on port 24060 at loopback.
