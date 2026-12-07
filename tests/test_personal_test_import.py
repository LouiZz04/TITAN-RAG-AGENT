"""Infrastructure tests only, not Hassan's NetworkX task acceptance tests."""
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest


def load(name):
    spec=importlib.util.spec_from_file_location(name,Path('scripts')/(name+'.py'))
    mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
    return mod

importer=load('integrer_tests_hassan')
validator=load('valider_lot_hassan')


class PersonalTestsImport(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name)
        self.path=self.root/'taches.jsonl'
        self.rows=[{'id':f'T{i}','tests':'','verifie_par':None,'auteur':'C','statut':'pending'} for i in range(11,16)]
        self.path.write_text(''.join(json.dumps(r)+'\n' for r in self.rows))
        self.code="marker = 'fixture—not a task test'\nassert isinstance(marker, str)\n"
        (self.root/'T11.py').write_text(self.code)

    def test_preview_does_not_write(self):
        original=self.path.read_bytes()
        report=importer.integrate(self.path,self.root,['T11'])
        self.assertEqual(report['changed'],['T11'])
        self.assertEqual(self.path.read_bytes(),original)

    def test_import_only_changes_tests_and_keeps_backup(self):
        original=self.path.read_bytes()
        report=importer.integrate(self.path,self.root,['T11'],True,self.root/'backup')
        rows=[json.loads(s) for s in self.path.read_text().splitlines()]
        expected=[dict(r) for r in self.rows];expected[0]['tests']=self.code
        self.assertEqual(rows,expected)
        self.assertEqual(Path(report['backup']).read_bytes(),original)

    def test_invalid_batch_leaves_file_intact(self):
        original=self.path.read_bytes()
        (self.root/'T12.py').write_text('# A_COMPLETER\n')
        with self.assertRaises(ValueError):
            importer.integrate(self.path,self.root,['T11','T12'],True,self.root/'backup')
        self.assertEqual(self.path.read_bytes(),original)

    def test_rejects_missing_assert_and_syntax_error(self):
        for code,error in [('print(1)',ValueError),('assert (',SyntaxError),('assert ...',ValueError)]:
            (self.root/'T11.py').write_text(code)
            with self.assertRaises(error):
                importer.prepare(self.path,self.root,['T11'])

    def test_exit_codes_distinguish_failure_and_pending(self):
        report={'structural_errors':[],'task_runs':[],'missing_tests':['T11']}
        self.assertEqual(validator.exit_status(report),2)
        report['task_runs']=[{'status':'execution_error'}]
        self.assertEqual(validator.exit_status(report),1)
        report['missing_tests']=[];report['task_runs']=[{'status':'ok'}]
        self.assertEqual(validator.exit_status(report),0)

    def test_early_exit_is_not_a_pass(self):
        from unittest.mock import patch
        with patch.object(validator, 'Sandbox') as sandbox:
            sandbox.return_value._run.return_value={'status':'ok','stdout':'','stderr':''}
            self.assertEqual(validator.run_task('pass','assert 1')['status'],'incomplete_tests')

    def test_completion_marker_confirms_tests_ran_to_end(self):
        import ast
        from unittest.mock import patch
        def complete(code):
            marker=ast.parse(code).body[-1].value.args[0].value
            return {'status':'ok','stdout':marker+'\n','stderr':''}
        with patch.object(validator, 'Sandbox') as sandbox:
            sandbox.return_value._run.side_effect=complete
            self.assertEqual(validator.run_task('pass','assert 1')['status'],'ok')
