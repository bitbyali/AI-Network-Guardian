import argparse
import asyncio
import ctypes
import gc
import logging
import sys
from collections.abc import Sequence

from ainguard_agent.agent_loop import MonitoringAgent
from ainguard_agent.config import AgentConfig

_FORBIDDEN_SECRET_FLAGS = (
    "--token",
    "--agent-token",
    "--secret",
    "--api-key",
    "--password",
)


def parse_cli_args(argv: Sequence[str] | None = None) -> argparse.Namespace:
    raw_args = list(sys.argv[1:] if argv is None else argv)
    for arg in raw_args:
        flag_name = arg.split("=", 1)[0].strip().lower()
        if flag_name in _FORBIDDEN_SECRET_FLAGS:
            raise SystemExit(
                f"SECURITY ERROR: Passing secrets via CLI flag '{flag_name}' is prohibited "
                "(exposes credentials in /proc/<pid>/cmdline). "
                "Set AINGUARD_AGENT_TOKEN in a 0600 env file or environment variable."
            )

    parser = argparse.ArgumentParser(
        prog="ainguard-agent",
        description="AI Network Guardian — Least-Privilege Zero-Log Monitoring Agent",
    )
    parser.add_argument(
        "--env-file",
        default=None,
        help="Path to 0600 environment file (default: /etc/ainguard/agent.env on Linux)",
    )
    parser.add_argument(
        "--once",
        action="store_true",
        help="Collect and transmit a single metric sample then exit",
    )
    parser.add_argument(
        "--log-level",
        default="INFO",
        choices=["DEBUG", "INFO", "WARNING", "ERROR"],
        help="Structured logging verbosity",
    )
    return parser.parse_args(raw_args)


def main(argv: Sequence[str] | None = None) -> int:
    args = parse_cli_args(argv)
    logging.basicConfig(
        level=getattr(logging, args.log_level),
        format="%(asctime)s %(levelname)s [%(name)s] %(message)s",
    )
    config = AgentConfig.from_env(env_file=args.env_file)
    agent = MonitoringAgent(config)
    gc.collect()
    try:
        ctypes.CDLL("libc.so.6").malloc_trim(0)
    except Exception:
        pass
    asyncio.run(agent.run_forever(once=args.once))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
