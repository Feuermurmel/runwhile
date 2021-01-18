import argparse
import os
import signal
import subprocess
import sys
import time


def log(message):
    print(f'runwhile: {message}', file=sys.stderr, flush=True)


class UserError(Exception):
    def __init__(self, message, *args):
        super().__init__(message.format(*args))


def parse_args():
    parser = argparse.ArgumentParser()

    parser.add_argument('condition')
    parser.add_argument('command', nargs='...')

    return parser.parse_args()


class Manager:
    def __init__(self, command):
        self._command = command
        self._process = None

    def set_running(self):
        if self._process is None:
            log('Starting.')

            self._process = \
                subprocess.Popen(self._command, start_new_session=True)

    def set_stopped(self):
        if self._process is not None:
            log('Stopping.')

            try:
                os.killpg(self._process.pid, signal.SIGTERM)
            except PermissionError:
                # Happens when the process has already exited.
                pass

            self._process.wait()
            self._process = None


def main(condition, command):
    manager = Manager(command)

    try:
        while True:
            should_be_running = not subprocess.call(['bash', '-c', condition])

            if should_be_running:
                manager.set_running()
            else:
                manager.set_stopped()

            time.sleep(1)
    finally:
        manager.set_stopped()


def entry_point():
    try:
        main(**vars(parse_args()))
    except KeyboardInterrupt:
        pass
    except UserError as e:
        log(f'error: {e}')
        sys.exit(2)
