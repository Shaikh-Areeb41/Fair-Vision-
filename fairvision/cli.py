import argparse

from fairvision import __version__

LOCAL = {"127.0.0.1", "localhost", "::1"}


def check_bind(host: str, unsafe: bool) -> None:
    """There is no login, so a public address needs an explicit, unsafe choice."""
    if host not in LOCAL and not unsafe:
        raise SystemExit(f"Refusing to listen on {host}: FairVision has no login. Pass --unsafe-public to do it anyway.")


def main() -> None:
    parser = argparse.ArgumentParser(prog="fairvision")
    parser.add_argument("--version", action="version", version=f"fairvision {__version__}")
    serve = parser.add_subparsers(dest="command").add_parser("serve", help="Run the API")
    serve.add_argument("--host", default="127.0.0.1")
    serve.add_argument("--port", type=int, default=8000)
    serve.add_argument("--unsafe-public", action="store_true")
    args = parser.parse_args()
    if args.command == "serve":
        check_bind(args.host, args.unsafe_public)
        import uvicorn

        uvicorn.run("fairvision.server.app:create_app", factory=True, host=args.host, port=args.port)


if __name__ == "__main__":
    main()
