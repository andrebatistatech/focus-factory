"""`python -m factory <runs dir> <run id> <command> [arguments]`, called by scripts/factory.sh."""

import sys
from pathlib import Path

from factory.machine import Run
from factory.task import TaskError


def main(argv: list[str]) -> int:
    runs, run_id, command, *arguments = argv
    run = Run(Path(runs), run_id)
    try:
        if command == "start":
            run.start(arguments[0])
        elif command == "next":
            print(run.next())
        elif command == "agent-done":
            run.agent_done(int(arguments[0]))
        elif command == "checked":
            run.checked(int(arguments[0]), int(arguments[1]))
        elif command == "committed":
            run.committed()
        elif command == "gated":
            run.gated(int(arguments[0]))
        else:
            print(f"error: unknown command {command}", file=sys.stderr)
            return 2
    except TaskError as error:
        print(f"error: {error}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
