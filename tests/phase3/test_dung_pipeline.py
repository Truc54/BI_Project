"""Chạy từ thư mục gốc: python -m unittest discover -s tests/phase3"""
from contextlib import redirect_stdout
from datetime import datetime
import io
import json
from pathlib import Path
import runpy
import sys
from types import ModuleType
import unittest
from unittest.mock import MagicMock, patch


ROOT = Path(__file__).resolve().parents[2]


def block(folder, name):
    decorators = {key: lambda f: f for key in ('custom', 'test', 'data_loader', 'condition')}
    return runpy.run_path(str(ROOT / 'lab_project' / folder / f'{name}.py'),
                          init_globals=decorators)[name]


class TestDungPipeline(unittest.TestCase):
    def setUp(self):
        # Chạy code block thật, thay thế kết nối DB, Parquet và tiến trình dbt.
        modules = {k: ModuleType(k) for k in (
            'pandas', 'psycopg2', 'mage_ai.settings.repo', 'mage_ai.io.config'
        )}
        self.db = modules['psycopg2'].connect = MagicMock()
        self.conn = self.db.return_value
        self.cursor = self.conn.cursor.return_value
        self.cursor.fetchone.return_value = (datetime(2022, 5, 1),)
        self.read = modules['pandas'].read_parquet = MagicMock()
        self.read.return_value.empty = False
        modules['mage_ai.settings.repo'].get_repo_path = lambda: str(ROOT / 'lab_project')
        modules['mage_ai.io.config'].ConfigFileLoader = MagicMock()
        stubs = patch.dict(sys.modules, modules)
        stubs.start()
        self.addCleanup(stubs.stop)
        self.window = block('data_loaders', 'get_extraction_window')
        self.pending = block('conditionals', 'has_pending_months')
        self.load = block('data_loaders', 'load_source_files')
        self.dbt = block('custom', 'run_dbt_transforms')
        self.commit = block('custom', 'commit_watermark')
        self.payload = dict(load_mode='incremental', batch_month='2022-06',
                            file_name='yellow_tripdata_2022-06.parquet',
                            rows_read=5, rows_inserted=5, cet='2022-06-01 00:00:00')
        self.output = redirect_stdout(io.StringIO())
        self.output.__enter__()
        self.addCleanup(self.output.__exit__, None, None, None)

    def test_end_of_period_skips_without_reading(self):
        self.cursor.fetchone.return_value = (datetime(2023, 12, 1),)
        window = self.window()
        self.assertFalse(self.pending(window))
        self.assertEqual(self.load(window)['status'], 'SKIPPED')
        self.read.assert_not_called()

    def test_db_error_propagates(self):
        self.db.side_effect = ConnectionError('offline')
        with self.assertRaises(ConnectionError):
            self.window()
        self.read.assert_not_called()

    def test_incomplete_full_load_fails_before_parquet_read(self):
        with patch.object(Path, 'is_file', lambda p: '2022-10' not in p.name):
            with self.assertRaisesRegex(FileNotFoundError, '2022-10'):
                self.load(self.window(load_mode='full'))
        self.read.assert_not_called()

    def test_forward_gap_blocked_before_stage_and_at_commit(self):
        with self.assertRaises(ValueError):
            self.load(self.window(batch_month='2022-07'))
        self.read.assert_not_called()
        with self.assertRaises(ValueError):
            self.commit(dict(self.payload, batch_month='2022-07', cet='2022-07-01',
                             dbt_status='SUCCESS', dbt_test_status='SUCCESS'))
        self.conn.rollback.assert_called_once()
        self.conn.commit.assert_not_called()

    @patch('subprocess.Popen')
    def test_replay_targets_old_month_and_keeps_lset(self, popen):
        window = self.window(batch_month='2022-03')
        self.assertTrue(self.pending(window))
        with patch.object(Path, 'is_file', return_value=True):
            self.assertEqual(self.load(window)['months'], ['2022-03'])
        popen.return_value.stdout = None
        popen.return_value.wait.return_value = 0
        result = self.dbt(dict(self.payload, batch_month='2022-03', cet=window['cet']),
                          dbt_run_tests=False, dbt_select='dim_date')
        run, test = [call.args[0] for call in popen.call_args_list]
        self.assertEqual(json.loads(run[run.index('--vars') + 1])['ingestion_month'], '2022-03')
        self.assertEqual(test[1], 'test')
        self.assertNotIn('--select', test)
        self.assertNotIn('--vars', test)
        self.assertEqual(self.commit(result)['committed_watermark'], '2022-05-01 00:00:00')

    def test_missing_test_status_cannot_commit(self):
        with self.assertRaises(ValueError):
            self.commit(dict(self.payload, dbt_status='SUCCESS'))
        self.db.assert_not_called()

    @patch('subprocess.Popen')
    def test_first_batch_and_year_boundary(self, popen):
        popen.return_value.stdout = None
        popen.return_value.wait.return_value = 0
        for previous, month in [(datetime(1900, 1, 1), '2022-01'),
                                (datetime(2022, 12, 1), '2023-01')]:
            with self.subTest(month=month):
                self.cursor.fetchone.return_value = (previous,)
                window = self.window()
                with patch.object(Path, 'is_file', return_value=True):
                    self.assertEqual(self.load(window)['months'], [month])
                result = self.dbt(dict(self.payload, **window, batch_month=month))
                self.assertEqual(self.commit(result)['committed_watermark'], window['cet'])

    @patch('subprocess.Popen')
    def test_dbt_failures_do_not_advance_lset(self, popen):
        for codes in ([1], [0, 1]):
            with self.subTest(codes=codes):
                self.conn.reset_mock()
                popen.return_value.stdout = None
                popen.return_value.wait.side_effect = codes
                with self.assertRaises(RuntimeError):
                    self.dbt(self.payload)
                update, insert = self.cursor.execute.call_args_list
                self.assertNotIn('lset', update.args[0].lower())
                self.assertIn('FAILED', update.args[0])
                self.assertIn('FAILED', insert.args[0])
                self.conn.commit.assert_called_once()

    @patch('subprocess.Popen')
    def test_final_acceptance_and_successful_commit(self, popen):
        for mode, previous in [('full', datetime(1900, 1, 1)),
                               ('incremental', datetime(2023, 11, 1))]:
            with self.subTest(mode=mode):
                popen.reset_mock()
                popen.return_value.stdout = None
                popen.return_value.wait.return_value = 0
                self.cursor.fetchone.return_value = (previous,)
                batch = dict(self.payload, load_mode=mode, cet='2023-12-01 00:00:00',
                             batch_month='2022-01' if mode == 'full' else '2023-12')
                result = self.dbt(batch)
                run, test = [call.args[0] for call in popen.call_args_list]
                self.assertEqual('--full-refresh' in run, mode == 'full')
                self.assertTrue(json.loads(test[test.index('--vars') + 1])['phase3_acceptance'])
                self.assertEqual(self.commit(result)['committed_watermark'], batch['cet'])
