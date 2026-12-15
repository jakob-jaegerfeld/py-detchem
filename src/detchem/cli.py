"""py-detchem command-line interface."""

from __future__ import annotations

import argparse
import getpass
import os
import subprocess
import sys
import tempfile
from pathlib import Path

from detchem.config import (
    KNOWN_BINARIES,
    config_path,
    link_binaries,
    load_config,
    save_config,
    unlink_binaries,
)
from detchem.utils.get_binary_path import get_binary_path


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(
        prog="py-detchem",
        description="Configure DETCHEM binaries and license for py-detchem.",
    )
    sub = parser.add_subparsers(dest="command")

    p_init = sub.add_parser("init", help="Link binaries and activate a DETCHEM license key")
    p_init.add_argument(
        "directory",
        nargs="?",
        default=None,
        help="Directory containing DETCHEM binaries (prompted if omitted)",
    )
    p_init.add_argument("--force", action="store_true", help="Link even if no known binaries are found")
    p_init.add_argument("--license-key", default=None, help="License key (non-interactive)")

    p_link = sub.add_parser("link-binaries", help="Point py-detchem at a DETCHEM binary directory")
    p_link.add_argument("directory", help="Directory containing DETCHEM binaries")
    p_link.add_argument("--force", action="store_true", help="Link even if no known binaries are found")

    p_act = sub.add_parser("activate-license", help="Activate a DETCHEM license key using a linked binary")
    p_act.add_argument("--license-key", default=None, help="License key (non-interactive)")

    sub.add_parser("show-binaries", help="Show resolved binary directory and license status")
    sub.add_parser("unlink-binaries", help="Remove binary_dir from the user config")

    args = parser.parse_args(argv)
    if not args.command:
        parser.print_help()
        raise SystemExit(0)

    if args.command == "link-binaries":
        try:
            path = link_binaries(args.directory, force=args.force)
        except FileNotFoundError as e:
            print(e, file=sys.stderr)
            raise SystemExit(1)
        print(f"Linked binaries. Config written to {path}")
        return

    if args.command == "unlink-binaries":
        unlink_binaries()
        print("Removed binary_dir from config.")
        return

    if args.command == "show-binaries":
        env_dir = os.environ.get("DETCHEM_BINARY_DIR")
        data = load_config()
        configured = data.get("binary_dir")
        print(f"Config file: {config_path()}")
        if env_dir:
            print(f"Binary dir (DETCHEM_BINARY_DIR): {env_dir}")
        elif configured:
            print(f"Binary dir (config): {configured}")
        else:
            pkg = Path(__file__).resolve().parent / "binaries"
            print(f"Binary dir (in-package fallback): {pkg}")
        if os.environ.get("DETCHEM_LICENSE_KEY"):
            print("License key: set via DETCHEM_LICENSE_KEY")
        elif data.get("license_key"):
            print("License key: set in config (hidden)")
        else:
            print("License key: not set")
        return

    if args.command in ("init", "activate-license"):
        if args.command == "init":
            directory = args.directory
            if not directory:
                if sys.stdin.isatty():
                    print("Please provide the path to the folder with the DETCHEM binaries.")
                    print("These can be requested from jakob.jaegerfeld@kit.edu")
                    print()
                    directory = input("Path to DETCHEM binaries: ").strip()
                else:
                    print(
                        "No binary directory: pass the path as an argument "
                        "or run interactively.",
                        file=sys.stderr,
                    )
                    raise SystemExit(1)
                if not directory:
                    print("Empty binary directory path.", file=sys.stderr)
                    raise SystemExit(1)
            try:
                path = link_binaries(directory, force=args.force)
            except FileNotFoundError as e:
                print(e, file=sys.stderr)
                raise SystemExit(1)
            print(f"Linked binaries. Config written to {path}")
            print()

        key = args.license_key or os.environ.get("DETCHEM_LICENSE_KEY")
        prompted_key = False
        if not key:
            if sys.stdin.isatty():
                print("If you have executed DETCHEM on this machine before, you can skip this step.")
                key = getpass.getpass("DETCHEM license key (leave empty to skip): ")
                prompted_key = True
            else:
                print(
                    "No license key: pass --license-key, set DETCHEM_LICENSE_KEY, "
                    "or run interactively.",
                    file=sys.stderr,
                )
                raise SystemExit(1)
        if not key.strip():
            if args.command == "init" and prompted_key:
                print("License activation skipped.")
                return
            print("Empty license key.", file=sys.stderr)
            raise SystemExit(1)

        # Pick first available known binary for --confirm-agreement
        binary_path = None
        for name in KNOWN_BINARIES:
            try:
                binary_path = get_binary_path(name)
                break
            except FileNotFoundError:
                continue
        if binary_path is None:
            print("No linked DETCHEM binary found to activate the license.", file=sys.stderr)
            raise SystemExit(1)

        with tempfile.TemporaryDirectory(prefix="py-detchem-license-") as tmp:
            result = subprocess.run(
                [binary_path, "--confirm-agreement", "-k", key.strip()],
                cwd=tmp,
                capture_output=True,
                text=True,
                check=False,
                timeout=60,
            )
        if result.returncode != 0:
            if result.stdout:
                print(result.stdout, end="" if result.stdout.endswith("\n") else "\n")
            if result.stderr:
                print(result.stderr, end="" if result.stderr.endswith("\n") else "\n", file=sys.stderr)
            print(f"License activation failed (exit {result.returncode}).", file=sys.stderr)
            raise SystemExit(1)

        data = load_config()
        data["license_key"] = key.strip()
        save_config(data)
        print("License activated and saved to config.")
        return

    parser.print_help()
    raise SystemExit(1)


if __name__ == "__main__":
    main()
