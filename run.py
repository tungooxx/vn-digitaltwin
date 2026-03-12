"""Entry point for the Digital Twin server."""

import uvicorn


def main():
    uvicorn.run(
        "digitaltwin.app:create_app",
        factory=True,
        host="0.0.0.0",
        port=8888,
        reload=True,
        reload_dirs=["src", "web"],
    )


if __name__ == "__main__":
    main()
