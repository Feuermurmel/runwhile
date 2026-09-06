import argparse
import os
import shlex
import signal
import subprocess
import sys
import time
from argparse import Namespace
from dataclasses import dataclass
from subprocess import Popen


def log(message: str) -> None:
    print(f"runwhile: {message}", file=sys.stderr, flush=True)


def parse_args() -> Namespace:
    parser = argparse.ArgumentParser()

    parser.add_argument("condition")
    parser.add_argument("command", nargs="...")

    return parser.parse_args()


@dataclass
class Manager:
    command: list[str]
    process: Popen[bytes] | None = None

    @property
    def running(self) -> bool:
        return self.process is not None

    def set_running(self) -> None:
        assert self.process is None

        log(f"Starting command: {shlex.join(self.command)}")

        self.process = Popen(self.command, start_new_session=True)

    def set_stopped(self) -> None:
        assert self.process is not None

        log("Stopping...")

        try:
            os.killpg(self.process.pid, signal.SIGTERM)
        except PermissionError:
            # Happens when the process has already exited.
            pass

        self.process.wait()
        self.process = None

        log("Command stopped.")


def main(condition: str, command: list[str]) -> None:
    manager = Manager(command)

    def should_be_running() -> bool:
        return not subprocess.call(["bash", "-c", condition])

    while True:
        waiting_logged = False

        while not should_be_running():
            if not waiting_logged:
                waiting_logged = True

                log(f"Waiting for condition to become true: {shlex.quote(condition)}")

            time.sleep(1)

        manager.set_running()

        try:
            while should_be_running():
                time.sleep(1)
        finally:
            manager.set_stopped()


def entry_point() -> None:
    try:
        main(**vars(parse_args()))
    except KeyboardInterrupt:
        pass
