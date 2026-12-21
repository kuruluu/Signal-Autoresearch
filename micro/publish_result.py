"""Publish an immutable, complete local research artifact or verify its prior value."""
import json,os,tempfile

def publish(dest,value):
    raw=(json.dumps(value,indent=2,allow_nan=False)+'\n').encode()
    if not dest.exists():
        with tempfile.NamedTemporaryFile(dir=dest.parent,delete=False,suffix='.partial') as f:
            f.write(raw)
            f.flush()
            os.fsync(f.fileno())
        try:
            os.link(f.name,dest)
        except FileExistsError:
            pass
        finally:
            os.unlink(f.name)
    if dest.read_text()!=raw.decode():
        raise ValueError('different or incomplete archived artifact '+dest.name)
