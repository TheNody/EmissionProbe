"""Produce machine-readable evidence from actual unittest execution."""
import json
import platform
import sys
import unittest
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


class Result(unittest.TextTestResult):
    def __init__(self, *a, **k):
        super().__init__(*a, **k); self.records = []
    def addSuccess(self, test):
        super().addSuccess(test); self.records.append({'test': test.id(), 'status': 'PASS'})
    def addFailure(self, test, err):
        super().addFailure(test, err); self.records.append({'test': test.id(), 'status': 'FAIL'})
    def addError(self, test, err):
        super().addError(test, err); self.records.append({'test': test.id(), 'status': 'ERROR'})


suite = unittest.defaultTestLoader.discover(str(ROOT / 'tests'), top_level_dir=str(ROOT))
result = unittest.TextTestRunner(verbosity=2, resultclass=Result).run(suite)
evidence = {'executed_at': datetime.now().astimezone().isoformat(), 'python': platform.python_version(),
            'platform': platform.platform(), 'tests_run': result.testsRun,
            'passed': result.testsRun-len(result.failures)-len(result.errors),
            'failures': len(result.failures), 'errors': len(result.errors), 'results': result.records}
path = ROOT / 'deliverables/evidence/tests.json'; path.parent.mkdir(parents=True, exist_ok=True)
path.write_text(json.dumps(evidence, ensure_ascii=False, indent=2), encoding='utf-8')
sys.exit(0 if result.wasSuccessful() else 1)
