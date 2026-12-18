"""Temporary AC-only idle sleep request. No permanent power plan changes."""
import ctypes,json,os,sqlite3,time
from ctypes import wintypes
from pathlib import Path
from paper_inbox import ROOT
import watchdog

class Power(ctypes.Structure):
    _fields_=[('ac',wintypes.BYTE),('battery',wintypes.BYTE),
              ('percent',wintypes.BYTE),('flags',wintypes.BYTE),
              ('remaining',wintypes.DWORD),('full',wintypes.DWORD)]

def eligible():
    power=Power()
    if not ctypes.windll.kernel32.GetSystemPowerStatus(ctypes.byref(power)) or power.ac!=1:
        return 'no AC'
    if not watchdog.alive():
        return 'worker stopped'
    for file,sql,want in [(ROOT.parent/'lab.db',"select value from settings where name='mode'",'run'),
                (ROOT/'reading.db','select 1 from work where finished is null limit 1',1)]:
        db=sqlite3.connect(file.as_uri()+'?mode=ro',uri=True)
        try:
            if db.execute(sql).fetchone()!=(want,):
                return 'paused or complete'
        finally:
            db.close()
    return 'active'

def main():
    until=time.time()+9*3600
    flag=ctypes.windll.kernel32.SetThreadExecutionState
    flag.argtypes=[wintypes.DWORD]
    flag.restype=wintypes.DWORD
    def save(status):
        (ROOT/'overnight.json').write_text(json.dumps(dict(pid=os.getpid(),until=until,at=time.time(),status=status)))
    reason='expired'
    try:
        while time.time()<until:
            status=eligible()
            if status!='active':
                reason=status
                break
            if not flag(0x80000001):
                reason='request failed'
                break
            save(status)
            time.sleep(30)
    finally:
        flag(0x80000000)
        save(reason)

if __name__=='__main__':
    main()
