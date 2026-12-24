import argparse

from fairvision import __version__


def main() -> None:
    parser = argparse.ArgumentParser(prog="fairvision")
    parser.add_argument("--version", action="version", version=f"fairvision {__version__}")
    parser.parse_args()


if __name__ == "__main__":
    main()
