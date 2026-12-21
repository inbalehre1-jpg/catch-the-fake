"""Print the SHA-256 of a file (used to commit to a key before the reveal).

Usage: python tools/keyhash.py FILE
"""
import hashlib
import sys


def sha256_file(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def main() -> None:
    if len(sys.argv) != 2:
        sys.exit("usage: python tools/keyhash.py FILE")
    print(sha256_file(sys.argv[1]))


if __name__ == "__main__":
    main()
