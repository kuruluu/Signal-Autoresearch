"""Automatic local receipts for live completed briefs, never previews."""
import sqlite3
import paper_inbox as m

def install(db):
    db.executescript("""
    CREATE TABLE IF NOT EXISTS receipts(
        job INTEGER PRIMARY KEY, paper TEXT, completed REAL,
        covered INTEGER, expected INTEGER, issues INTEGER, status TEXT);
    CREATE TRIGGER IF NOT EXISTS brief_receipt_v1 AFTER UPDATE OF result ON work
    WHEN NEW.kind='brief' AND NEW.result IS NOT NULL
    BEGIN
        INSERT OR IGNORE INTO receipts
        WITH RECURSIVE tree(id,kind,result,body,error) AS (
            SELECT id,kind,result,body,error FROM work WHERE id=NEW.id
            UNION
            SELECT child.id,child.kind,child.result,child.body,child.error
            FROM tree parent JOIN json_each(parent.result,'$.children') ids
            JOIN work child ON child.id=ids.value AND child.paper=NEW.paper AND child.id<parent.id
        ), totals AS (
            SELECT count(*) FILTER(WHERE kind='read') covered,
                (SELECT count(*) FROM work WHERE paper=NEW.paper AND kind='read') expected,
                sum(CASE WHEN result IS NULL OR error IS NOT NULL OR
                    (kind='read' AND (
                    json_extract(body,'$['||(cast(json_extract(result,'$.line') AS integer)-1)||'][1]')
                    IS NOT json_extract(result,'$.evidence') OR
                    json_extract(body,'$['||(cast(json_extract(result,'$.line') AS integer)-1)||'][0]')
                    IS NOT json_extract(result,'$.page'))) THEN 1 ELSE 0 END) issues
            FROM tree
        )
        SELECT NEW.id,NEW.paper,NEW.finished,covered,expected,issues,
            CASE WHEN covered=expected AND expected>0 AND issues=0 THEN 'chain checked' ELSE 'review' END
        FROM totals;
    END;
    """)

if __name__=='__main__':
    db=m.connect()
    install(db)
    print([tuple(x) for x in db.execute('select job,covered,expected,issues,status from receipts')])
