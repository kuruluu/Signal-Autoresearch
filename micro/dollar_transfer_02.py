"""Calendar extension only. Preserve the failed original sample."""
import dollar_transfer as v1
import json,sys
import translation as tr
import range_2022_panel as rp
import stock_q4 as q4

def run():
    v1.verify_pin()
    check=tr.idle_check()
    check()
    panel,audit=rp.load(check)
    assert audit==json.loads((tr.HERE/'range_2022_panel_result.json').read_text())
    first=v1.annual(panel,'2022',check)
    check()
    panel,report=q4.extension(check)
    assert report['earlier_formation_dates_verified']==187 and panel[0][-1]=='2023-12-29'
    second=v1.annual(panel,'2023',check)
    check()
    v1.publish(tr.HERE/'dollar_transfer_02_result.json',dict(first=first,second=second,
        extension=q4.PIN,screen=first['passed'] and second['passed'],promotion=False))

if __name__=='__main__':
    if not __debug__ or sys.argv[1:]!=['--historical']:
        raise RuntimeError('explicit historical run required')
    run()
