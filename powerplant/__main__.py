"""Run the API the way the challenge asks: on port 8888."""

import uvicorn


def main() -> None:
    uvicorn.run("powerplant.api.app:app", host="0.0.0.0", port=8888)


if __name__ == "__main__":
    main()