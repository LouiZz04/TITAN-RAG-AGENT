import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from verifdoc.sandbox import Sandbox, MAX_OUTPUT


class PolicyTest(unittest.TestCase):
    def test_policy(self):
        for code in ['import socket', 'from os import environ', 'open("x")', '().__class__', 'exec("pass")']:
            self.assertEqual(Sandbox().execute(code)['status'], 'policy_rejected')

    def test_missing_isolation_fails_closed(self):
        with patch('verifdoc.sandbox.shutil.which', return_value=None):
            self.assertEqual(Sandbox().execute('print(1)')['status'], 'unavailable')


class IsolationTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.box = Sandbox()
        probe = cls.box.execute('print("ready")')
        if probe['status'] == 'unavailable':
            raise unittest.SkipTest(probe['stderr'])
        if probe['status'] != 'ok' or probe['stdout'].strip() != 'ready':
            raise RuntimeError(str(probe))

    def probe(self, code):
        result = self.box._run(code)
        self.assertEqual(result['status'], 'ok', result)
        self.assertIn('verified', result['stdout'])

    def test_legitimate_networkx(self):
        result = self.box.execute('import networkx as nx\ng = nx.DiGraph()\ng.add_edge("s", "t", capacity=3)\nprint(nx.maximum_flow_value(g, "s", "t"))')
        self.assertEqual(result['status'], 'ok', result)
        self.assertEqual(result['stdout'].strip(), '3')

    def test_host_files_and_env(self):
        with tempfile.TemporaryDirectory() as directory:
            marker = Path(directory) / 'marker'
            marker.write_text('benign-marker')
            with patch.dict(os.environ, {'VERIFDOC_BENIGN_MARKER': 'hidden'}):
                self.probe(f'import os\nassert not os.path.exists({str(marker)!r})\nassert not os.path.exists({str(Path.cwd())!r})\nassert "VERIFDOC_BENIGN_MARKER" not in os.environ\nprint("verified")')
            self.assertEqual(marker.read_text(), 'benign-marker')

    def test_readonly_and_scratch(self):
        self.probe('from pathlib import Path\ntry:\n Path("/usr/verifdoc-benign-test").write_text("x")\nexcept OSError:\n pass\nelse:\n raise AssertionError("runtime writable")\nPath("/tmp/local").write_text("ok")\nprint("verified")')
        self.probe('from pathlib import Path\nassert not Path("/tmp/local").exists()\nprint("verified")')

    def test_network_namespace(self):
        # Only a local listener, no external traffic. Policy is bypassed to test OS isolation.
        import socket
        with socket.socket() as listener:
            listener.bind(('127.0.0.1', 0))
            listener.listen()
            port = listener.getsockname()[1]
            self.probe(f'import socket\ns=socket.socket()\ns.settimeout(0.5)\nassert s.connect_ex(("127.0.0.1", {port})) != 0\nprint("verified")')

    def test_memory_limit(self):
        self.probe('try:\n x=bytearray(512*1024*1024)\nexcept MemoryError:\n print("verified")\nelse:\n raise AssertionError("memory not limited")')

    def test_process_limit(self):
        self.probe('import os\ntry:\n pid=os.fork()\nexcept OSError:\n print("verified")\nelse:\n if pid == 0: os._exit(0)\n os.waitpid(pid,0)\n raise AssertionError("fork allowed")')

    def test_file_size(self):
        self.probe('try:\n with open("/tmp/big", "wb") as f: f.write(b"x"*(2*1024*1024))\nexcept OSError:\n print("verified")\nelse:\n raise AssertionError("file limit absent")')

    def test_cpu_limit(self):
        result = self.box._run('while True: pass')
        self.assertEqual(result['status'], 'execution_error', result)
        self.assertNotEqual(result['returncode'], 0)
        self.assertLess(result['duration_s'], 4)

    def test_wall_limit(self):
        result = self.box._run('import time\ntime.sleep(10)')
        self.assertEqual(result['status'], 'timeout', result)
        self.assertLess(result['duration_s'], 6)

    def test_output_limit(self):
        result = self.box.execute('while True: print("x" * 4000)')
        self.assertEqual(result['status'], 'output_limit', result)
        self.assertLessEqual(len(result['stdout']) + len(result['stderr']), MAX_OUTPUT)

    def test_file_descriptor_limit(self):
        self.probe('files=[]\ntry:\n for i in range(100): files.append(open("/dev/null"))\nexcept OSError:\n print("verified")\nelse:\n raise AssertionError("descriptor limit absent")')

    def test_scratch_total_limit(self):
        self.probe('try:\n for i in range(32):\n  with open("/tmp/file"+str(i), "wb") as f: f.write(b"x"*1048576)\nexcept OSError as e:\n assert e.errno == 28\n print("verified")\nelse:\n raise AssertionError("scratch limit absent")')

    def test_hard_limits(self):
        self.probe('import resource\ntry:\n resource.setrlimit(resource.RLIMIT_AS,(1024**3,1024**3))\nexcept (ValueError,OSError):\n print("verified")\nelse:\n raise AssertionError("hard limit raised")')

    def test_closed_output_still_times_out(self):
        result=self.box._run('import os,time\nos.close(1)\nos.close(2)\ntime.sleep(10)')
        self.assertEqual(result['status'],'timeout',result)
