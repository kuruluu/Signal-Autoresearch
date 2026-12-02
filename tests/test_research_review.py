import json,tempfile,unittest
from pathlib import Path
from researchlab.research_review import pending_review,require_review_complete,record_review
from unittest.mock import patch
from researchlab import cycle_log


class ReviewTests(unittest.TestCase):
    def test_cycle_logger_stops_at_boundary(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td);research=root/'research';base=research/'replication_first';base.mkdir(parents=True)
            (base/'HANDOFF.txt').write_text('Existing handoff\n')
            (base/'RESEARCH_REVIEW_POLICY.json').write_text(json.dumps({'baseline_cycle':315,'interval_cycles':3}))
            with patch.object(cycle_log,'RESEARCH',research),patch.object(cycle_log,'ROOT',root):
                for n in [316,317,318]:cycle_log.record(n,True,'finding',[],'next test')
                rows=[json.loads(s) for s in (base/'cycles.jsonl').read_text().splitlines()]
                self.assertEqual(rows[-1]['methodology_review_due'],318)
                self.assertFalse(rows[-1]['continue'])
                self.assertIn('STOP new research',(root/'SIGNAL_RESEARCH_HANDOFF.txt').read_text())
                with self.assertRaises(ValueError):cycle_log.record(319,True,'finding',[],'next test')
                self.assertEqual(len((base/'cycles.jsonl').read_text().splitlines()),3)

    def test_three_completed_cycles_and_pause_preserved(self):
        policy={'baseline_cycle':315,'interval_cycles':3}
        cycles=[{'cycle':n} for n in [315,316,317]]
        self.assertIsNone(pending_review(cycles,policy,[]))
        cycles.append({'cycle':318})
        with tempfile.TemporaryDirectory() as td:
            base=Path(td);(base/'RESEARCH_REVIEW_POLICY.json').write_text(json.dumps(policy))
            (base/'cycles.jsonl').write_text(''.join(json.dumps(c)+'\n' for c in cycles))
            (base/'AUDIT.txt').write_text('Documented methodology checks and no-change rationale')
            with self.assertRaises(ValueError):require_review_complete(base,cycles)
            with self.assertRaises(ValueError):record_review(base,318,'report',[],['none'],['none'],['AUDIT.txt'],'paused')
            item=record_review(base,318,'report delivered',['diagnosis'],['no change with reason'],['no justified retests'],['AUDIT.txt'],'paused')
            self.assertFalse(item['resume_permitted'])
            require_review_complete(base,cycles)
            self.assertEqual(pending_review(cycles+[{'cycle':319},{'cycle':320},{'cycle':321}],policy,[item]),321)
            with self.assertRaises(ValueError):record_review(base,318,'report',['x'],['y'],['z'],['AUDIT.txt'],'active')


if __name__=='__main__':unittest.main()
