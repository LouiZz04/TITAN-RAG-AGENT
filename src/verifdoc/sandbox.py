"""Linux Bubblewrap isolation. Never falls back to running code on the host."""
import ast
import importlib.util
import json
import os
from pathlib import Path
import secrets
import selectors
import shutil
import signal
import subprocess
import sys
import tempfile
import time

MAX_OUTPUT = 16384
WALL_SECONDS = 4
IMPORTS = {'networkx', 'math', 'itertools', 'collections', 'heapq', 'functools'}
BLOCKED = {'eval', 'exec', 'compile', '__import__', 'open', 'input', 'breakpoint'}


def check_code(code):
    if not isinstance(code, str) or not code.strip() or len(code) > 16000:
        raise ValueError('Code vide ou trop long')
    tree = ast.parse(code)
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            if any(alias.name.split('.')[0] not in IMPORTS for alias in node.names):
                raise ValueError('Import interdit')
        if isinstance(node, ast.ImportFrom):
            if node.level or not node.module or node.module.split('.')[0] not in IMPORTS:
                raise ValueError('Import interdit')
        if isinstance(node, ast.Attribute) and node.attr.startswith('_'):
            raise ValueError('Attribut privé interdit')
        if isinstance(node, ast.Name) and (node.id in BLOCKED or node.id.startswith('__')):
            raise ValueError('Nom interdit')
    # This is defense in depth, not the security boundary. The OS isolates execution.


class Sandbox:
    def command(self):
        if sys.platform != 'linux' or not shutil.which('bwrap') or os.getuid() == 0:
            raise RuntimeError('Bac à sable indisponible : Linux, utilisateur non-root et bwrap requis')
        spec = importlib.util.find_spec('networkx')
        if spec is None:
            raise RuntimeError('NetworkX 3.7 absent')
        package = str(Path(spec.origin).parent.resolve())
        command = [shutil.which('bwrap'), '--unshare-all', '--unshare-net', '--unshare-user',
                   '--disable-userns', '--die-with-parent', '--new-session', '--cap-drop', 'ALL',
                   '--clearenv', '--setenv', 'PATH', '/usr/bin', '--setenv', 'HOME', '/tmp',
                   '--setenv', 'LANG', 'C.UTF-8', '--ro-bind', '/usr', '/usr']
        for path in ('/lib', '/lib64'):
            if Path(path).exists():
                command += ['--ro-bind', path, path]
        command += ['--dir', '/opt', '--dir', '/opt/site',
                    '--ro-bind', package, '/opt/site/networkx',
                    '--ro-bind', str(Path(__file__).with_name('_worker.py').resolve()), '/opt/worker.py',
                    '--dir', '/dev', '--ro-bind', '/dev/null', '/dev/null',
                    '--ro-bind', '/dev/urandom', '/dev/urandom',
                    '--size', str(16 * 1024 * 1024), '--tmpfs', '/tmp',
                    '--remount-ro', '/', '--chdir', '/tmp',
                    '/usr/bin/python3', '-I', '-B', '/opt/worker.py']
        return command

    def execute(self, code):
        try:
            check_code(code)
        except (ValueError, SyntaxError, RecursionError) as exc:
            return {'status': 'policy_rejected', 'stdout': '', 'stderr': str(exc)[:500]}
        return self._run(code)

    def _run(self, code):
        """Internal OS probe entry point; never exposed as a tool or model argument."""
        started = time.monotonic()
        try:
            command = self.command()
            with tempfile.TemporaryFile() as payload:
                payload.write(json.dumps({'code': code}).encode())
                payload.seek(0)
                process = subprocess.Popen(command, stdin=payload, stdout=subprocess.PIPE,
                                           stderr=subprocess.PIPE, env={}, start_new_session=True)
        except (OSError, RuntimeError) as exc:
            return {'status': 'unavailable', 'stdout': '', 'stderr': str(exc)[:500]}
        buffers = {'stdout': bytearray(), 'stderr': bytearray()}
        status = None
        def kill():
            try:
                os.killpg(process.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
        try:
            with selectors.DefaultSelector() as selector:
                for name in buffers:
                    selector.register(getattr(process, name), selectors.EVENT_READ, name)
                while selector.get_map():
                    remaining = WALL_SECONDS - (time.monotonic() - started)
                    if remaining <= 0:
                        status = 'timeout'
                        kill()
                        break
                    for key, _ in selector.select(min(0.1, remaining)):
                        data = os.read(key.fileobj.fileno(), 4096)
                        if not data:
                            selector.unregister(key.fileobj)
                            continue
                        capacity = MAX_OUTPUT - sum(map(len, buffers.values()))
                        buffers[key.data].extend(data[:capacity])
                        if len(data) > capacity:
                            status = 'output_limit'
                            kill()
                            break
                    if status:
                        break
                # Even closing stdout/stderr cannot bypass the wall-clock deadline.
                try:
                    process.wait(timeout=max(0.01, WALL_SECONDS - (time.monotonic() - started)))
                except subprocess.TimeoutExpired:
                    status = 'timeout'
                    kill()
                    process.wait()
        finally:
            kill()
            process.wait()
            process.stdout.close()
            process.stderr.close()
        result = {name: data.decode('utf-8', errors='replace') for name, data in buffers.items()}
        if status is None:
            status = 'ok' if process.returncode == 0 else 'execution_error'
            if result['stderr'].startswith('bwrap:'):
                status = 'unavailable'
        return dict(result, status=status, returncode=process.returncode,
                    duration_s=round(time.monotonic() - started, 4))


def check_solution(box, code, tests):
    """Replay hidden assertions in Bubblewrap, with no host evaluation fallback."""
    if not code.strip() or not tests.strip():
        return {'status': 'no_code' if not code.strip() else 'no_tests', 'reussi': False}
    marker = 'VERIFDOC_TESTS_DONE_' + secrets.token_hex(16)
    result = box.execute(code + '\n\n' + tests + '\nprint(' + repr(marker) + ')')
    lines = result.get('stdout', '').splitlines()
    return {**result, 'stdout': '\n'.join(line for line in lines if line != marker),
            'reussi': result['status'] == 'ok' and marker in lines}
