# powerplant-coding-challenge

A REST API that computes a production plan: given an hourly load, fuel prices
and a fleet of powerplants, it decides how much each plant must produce so the
total matches the load as cheaply as possible.

Solution to [CHALLENGE.md](CHALLENGE.md).

## Run

```bash
docker build -t powerplant .
docker run --rm -p 8888:8888 powerplant
```

Or locally, with Python 3.11+:

```bash
python -m venv .venv
.venv/bin/pip install -e ".[dev]"
.venv/bin/python -m powerplant
```

Either way the API listens on **port 8888**. Interactive documentation on
`/docs`, tests with `.venv/bin/pytest`.

```bash
curl -X POST http://localhost:8888/productionplan \
  -H 'Content-Type: application/json' -d @example_payloads/payload3.json
```

## `POST /productionplan`

Body as in `example_payloads/`. The response lists **every** plant, including
those left off:

```json
[{"name": "windpark1", "p": 90.0}, {"name": "gasfiredbig1", "p": 460.0}]
```

| Status | When |
|---|---|
| `200` | a plan was found |
| `422` | malformed payload, or a load the fleet cannot match (business message in `detail`) |
| `500` | the computed plan broke one of our own invariants; the stack trace stays in the logs |

Every response carries an `X-Request-ID`; every request is logged with its
status, duration, cost and committed units.
