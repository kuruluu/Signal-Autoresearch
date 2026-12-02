import json,tempfile,unittest
from pathlib import Path
from researchlab.research_context import compact_handoff,lookup


class ContextTests(unittest.TestCase):
    def test_bounded_recent_history(self):
        with tempfile.TemporaryDirectory() as td:
            base=Path(td)
            (base/'RESEARCH_MANDATE.json').write_text(json.dumps({'autonomous_run_status':'paused_by_user'}))
            cycles=[{'cycle':n,'findings':f'finding{n}','evidence':['results.json'],'next_step':'next'} for n in range(100)]
            s=compact_handoff(base,cycles)
            self.assertIn('paused_by_user',s);self.assertIn('CYCLE 99',s);self.assertNotIn('CYCLE 96',s)
            self.assertLess(len(s),12000)

    def test_catalog_lookup_includes_original_and_alias(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td);(root/'research/replication_first').mkdir(parents=True)
            for n,v in [('papers.json',[{'id':'P07','title':'Momentum crashes','doi':'10.1/example'}]),('catalog_metadata.json',[])]:
                (root/'research'/n).write_text(json.dumps(v))
            (root/'research/replication_first/paper_queue.json').write_text(json.dumps({'items':[{'id':'P197','title':'Momentum Crashes','canonical_paper_id':'P07'}]}))
            matches=lookup(root,'momentum crashes')
            self.assertEqual({r['id'] for r in matches},{'P07','P197'})


if __name__=='__main__':unittest.main()
