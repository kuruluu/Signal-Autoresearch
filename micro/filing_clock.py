"""Reporting-lag timing fixtures. No return data or security mapping."""
from datetime import date, datetime
from bisect import bisect_right

# CIK, accession, period end, accepted (as displayed), filed
MSFT=('789019','0000950170-23-014423','2023-03-31','2023-04-25 16:07:43','2023-04-25')
AAPL=('320193','0000320193-23-000064','2023-04-01','2023-05-04 18:03:52','2023-05-05')


def measure(row,sessions):
    cik,accession,end,accepted,filed=row
    end=date.fromisoformat(end)
    filed=date.fromisoformat(filed)
    received=datetime.fromisoformat(accepted).date()
    dates=list(map(date.fromisoformat,sessions))
    if not dates or dates!=sorted(set(dates)) or dates[-1].year>=2024:
        raise ValueError('invalid session calendar')
    if not end<=received<=filed<=dates[-1] or dates[0]>received:
        raise ValueError('date alignment')
    i=bisect_right(dates,filed)
    if i+1>=len(dates):
        raise ValueError('incomplete observation window')
    return (filed-end).days,(received-end).days,sessions[i],sessions[i+1]


def test():
    assert measure(MSFT,['2023-04-25','2023-04-26','2023-04-27'])==(25,25,'2023-04-26','2023-04-27')
    dates=['2023-05-04','2023-05-05','2023-05-08','2023-05-09']
    assert measure(AAPL,dates)==(34,33,'2023-05-08','2023-05-09')
    for bad in [dates[:-1],dates[::-1],dates+dates]:
        try:
            measure(AAPL,bad)
        except ValueError:
            continue
        raise AssertionError('invalid calendar accepted')


if __name__=='__main__':
    test()
    print('filing clock controls passed')
