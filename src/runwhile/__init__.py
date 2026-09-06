import argparse
import os
import shlex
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

    @property
    def running(self):
        return self._process is not None

    def set_running(self):
        assert self._process is None

        log(f'Starting command: {shlex.join(self._command)}')

        self._process = \
            subprocess.Popen(self._command, start_new_session=True)

    def set_stopped(self):
        log('Stopping...')

        try:
            os.killpg(self._process.pid, signal.SIGTERM)
        except PermissionError:
            # Happens when the process has already exited.
            pass

        self._process.wait()
        self._process = None

        log('Command stopped.')


def main(condition, command):
    manager = Manager(command)

    def should_be_running():
        return not subprocess.call(['bash', '-c', condition])

    while True:
        waiting_logged = False

        while not should_be_running():
            if not waiting_logged:
                waiting_logged = True

                log(f'Waiting for condition to become true: {shlex.quote(condition)}')

            time.sleep(1)

        manager.set_running()

        try:
            while should_be_running():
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
