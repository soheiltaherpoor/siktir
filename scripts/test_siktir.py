"""Offline regression checks. Never contact an agent service."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from uuid import uuid4

CLI = Path(__file__).with_name("siktir.py")
FA = "\u06af\u0632\u0627\u0631\u0634"


class CommandTests(unittest.TestCase):
    def invoke(self, *args, data="", **env):
        clean = {k:v for k,v in os.environ.items() if not k.startswith("SIKTIR_")}
        clean.update(env)
        return subprocess.run([sys.executable,"-I",str(CLI),*args], input=data,
                              capture_output=True, encoding="utf-8", env=clean, timeout=10)

    def test_preview(self):
        r = self.invoke("--dry-run","--lang","fa","-m","deep","-m","silent","-",data=FA,PATH="")
        self.assertEqual(r.returncode,0)
        self.assertIn("deep, silent",r.stdout)
        self.assertIn("Response language: Persian",r.stdout)
        self.assertTrue(r.stdout.strip().endswith(FA))

    def test_settings(self):
        r = self.invoke("--dry-run","--lang","en","task",SIKTIR_LANG="fa",SIKTIR_MODE="safe,economy")
        self.assertIn("safe, economy",r.stdout)
        self.assertIn("Response language: English",r.stdout)

    def test_invalid(self):
        for args in [[],["--resume","last"],["-m","fast","-m","deep","task"],
                     ["--stats","--verbose","task"],["--unknown"]]:
            self.assertNotEqual(self.invoke(*args,PATH="").returncode,0)

    def test_missing(self):
        self.assertIn("missing",self.invoke("--doctor",PATH="").stdout)
        self.assertNotEqual(self.invoke("task",PATH="").returncode,0)

    @unittest.skipUnless(os.name=="posix","Uses a temporary POSIX executable")
    def test_transport(self):
        session = str(uuid4())
        with tempfile.TemporaryDirectory() as folder:
            stub = Path(folder)/"codex"
            stub.write_text("#!"+sys.executable+"\n"+'''
import json,sys,os
task = sys.stdin.read().split("User task:\\n")[-1].strip()
print(json.dumps({"type":"thread.started","thread_id":"demo"}))
print(json.dumps({"type":"item.completed","item":{"type":"agent_message","text":"progress"}}))
print(json.dumps({"type":"item.completed","item":{"type":"command_execution","text":"PRIVATE"}}))
if task=="fail": sys.exit(7)
if task=="partial": sys.exit(0)
print(json.dumps({"type":"item.completed","item":{"type":"agent_message","text":json.dumps([sys.argv[1:],task])}}))
print(json.dumps({"type":"turn.completed","usage":{"output_tokens":12}}))
''')
            stub.chmod(0o700)
            r = self.invoke("--stats",FA,PATH=folder)
            self.assertEqual(json.loads(r.stdout),[["exec","--json","-"],FA])
            self.assertEqual(json.loads(r.stderr)["usage"]["output_tokens"],12)
            r = self.invoke("--resume",session,"--","--untrusted",PATH=folder)
            self.assertEqual(json.loads(r.stdout),[["exec","resume",session,"--json","-"],"--untrusted"])
            for task,code in [("fail",7),("partial",1)]:
                r = self.invoke(task,PATH=folder)
                self.assertEqual(r.returncode,code)
                self.assertFalse(r.stdout)


if __name__ == "__main__":
    unittest.main()
