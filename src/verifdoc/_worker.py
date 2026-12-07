"""Trusted worker mounted read-only. Limits are hard before any untrusted code runs."""
import json
import resource
import sys

request = json.loads(sys.stdin.read(100000))
for kind, value in [
    (resource.RLIMIT_AS, 256 * 1024 * 1024),
    (resource.RLIMIT_CPU, 2),
    (resource.RLIMIT_FSIZE, 1024 * 1024),
    (resource.RLIMIT_NOFILE, 32),
    (resource.RLIMIT_NPROC, 0),
    (resource.RLIMIT_CORE, 0),
]:
    resource.setrlimit(kind, (value, value))
sys.path.insert(0, '/opt/site')
import networkx
if networkx.__version__ != '3.7':
    raise RuntimeError('NetworkX 3.7 requis dans le bac à sable')
exec(compile(request['code'], '<verifdoc>', 'exec'), {'__name__': '__main__'})
