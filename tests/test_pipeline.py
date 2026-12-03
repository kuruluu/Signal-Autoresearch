import hashlib,json,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from researchlab.pipeline import cached_attempt,save_attempt,compact_result,preflight,run,fetch_cached,usage_report,search_cache


class PipelineTests(unittest.TestCase):
    def test_search_cache_returns_bounded_context_and_supports_revision(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td);(root/'search.json').write_text(json.dumps({'results':'x'*5000}))
            self.assertEqual(search_cache(root,'paper methods')['status'],'cache_miss')
            search_cache(root,'paper methods','search.json')
            r=search_cache(root,'paper methods');self.assertTrue(r['truncated']);self.assertEqual(len(r['summary']),2000)
            self.assertEqual(search_cache(root,'paper methods',revision='new information')['status'],'cache_miss')

    def test_usage_does_not_invent_tokens_or_treat_runs_as_research_success(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td);self.assertIsNone(usage_report(root)['recorded_tokens_per_useful_outcome'])
            p=root/'research/data';p.mkdir(parents=True)
            (p/'actual_model_usage.jsonl').write_text(json.dumps({'source':'actual usage export','total_tokens':1200,'outcome_id':'paper-x','outcome_type':'completed_investigation'})+'\n')
            r=usage_report(root);self.assertEqual(r['recorded_tokens_per_useful_outcome'],1200)
            self.assertEqual(r['runner_completions'],0)

    def test_cache_expiry_and_access_changes(self):
        with tempfile.TemporaryDirectory() as td:
            cache=Path(td);save_attempt(cache,'https://example.org/paper','403',now=100,retry_days=1)
            self.assertIsNotNone(cached_attempt(cache,'https://example.org/paper',now=101))
            self.assertIsNone(cached_attempt(cache,'https://example.org/paper',now=86500))
            self.assertIsNone(cached_attempt(cache,'https://example.org/paper','new-provider-access',now=101))

    def workspace(self,root):
        base=root/'research/replication_first';base.mkdir(parents=True)
        (base/'RESEARCH_MANDATE.json').write_text(json.dumps({'autonomous_run_status':'paused_by_user_after_cycle315'}))
        (root/'registration.json').write_text('{}');(root/'input.txt').write_text('safe synthetic input');(root/'code.py').write_text('pass')
        h=lambda name:hashlib.sha256((root/name).read_bytes()).hexdigest()
        m={'registration':'registration.json','registration_sha256':h('registration.json'),'inputs':{'input.txt':h('input.txt')},'code':{'code.py':h('code.py')},'mode':'offline','tests':['tests.synthetic'],'runner':'researchlab.synthetic','results':'results.json',
           'coverage':{'reviewed':True,'power_status':'not_established','data_end':'2021-12-31','limitations':['synthetic'],'regime_coverage':'reviewed but short'}}
        (root/'manifest.json').write_text(json.dumps(m));return m

    def test_pause_inputs_and_completed_results_block_execution(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td);self.workspace(root)
            self.assertTrue(preflight(root,'manifest.json')[1]['ready'])
            with patch('researchlab.pipeline.subprocess.run') as process:
                result=run(root,'manifest.json');self.assertEqual(result['status'],'blocked_before_execution');process.assert_not_called()
                self.assertEqual(fetch_cached(root,'P199')['status'],'paused_no_fetch')
            (root/'input.txt').write_text('changed');self.assertFalse(preflight(root,'manifest.json')[1]['ready'])
            (root/'results.json').write_text('{}');self.assertTrue(any('Completed results' in s for s in preflight(root,'manifest.json')[1]['errors']))

    def test_runner_combines_tests_logs_and_summary_without_repeating(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td);self.workspace(root)
            (root/'research/replication_first/RESEARCH_MANDATE.json').write_text(json.dumps({'autonomous_run_status':'active_until_user_pause_or_stop'}))
            def process(args,**kwargs):
                if args[2]=='researchlab.synthetic':(root/'results.json').write_text(json.dumps({'months':12,'gate':False,'large_raw_details':[0]*1000}))
            with patch('researchlab.pipeline.subprocess.run',side_effect=process) as runner:
                result=run(root,'manifest.json');self.assertEqual(result['status'],'completed');self.assertEqual(runner.call_count,2)
                self.assertNotIn('large_raw_details',result['summary'])
                self.assertEqual(run(root,'manifest.json')['status'],'blocked_before_execution');self.assertEqual(runner.call_count,2)
            metrics=json.loads((root/'research/data/pipeline_metrics.jsonl').read_text());self.assertIsNone(metrics['input_tokens'])


if __name__=='__main__':unittest.main()
