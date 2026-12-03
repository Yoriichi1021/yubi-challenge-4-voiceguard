"""Command-line interface for the VoiceGuard foundation."""

import argparse
from importlib.metadata import version


def main() -> int:
    parser = argparse.ArgumentParser(
        prog="voiceguard",
        description=(
            "VoiceGuard project foundation for independent voice-agent safety "
            "auditing. Phase 1 provides package information."
        ),
    )
    parser.add_argument(
        "--version", action="version", version=f"%(prog)s {version('voiceguard')}"
    )
    parser.parse_args()
    parser.print_help()
    return 0
