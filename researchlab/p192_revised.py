"""French-format reconstruction; July snapshot rows retain their missingness."""
import csv
import io
import numpy as np
import pandas as pd


def section(text,name):
    rows=[];started=False
    for row in csv.reader(io.StringIO(text.split(name,1)[1])):
        if row and len(row[0].strip())==6 and row[0].strip().isdigit():
            rows.append(row);started=True
        elif started:break
    if not rows or any(len(r)!=101 for r in rows):raise ValueError('Invalid 100-portfolio section')
    idx=pd.PeriodIndex([r[0].strip() for r in rows],freq='M')
    if not idx.equals(pd.period_range(idx[0],idx[-1],freq='M')):raise ValueError('Section calendar')
    a=pd.DataFrame([[float(v) for v in r[1:]] for r in rows],index=idx)
    return a.mask(a.isin([-99.99,-999]))


def rebuild(count,cap,ratio):
    if not count.index.equals(cap.index) or not cap.index.equals(ratio.index):raise ValueError('Calendar mismatch')
    if not count.columns.equals(cap.columns) or not cap.columns.equals(ratio.columns):raise ValueError('Portfolio mismatch')
    me=count.where(count>0)*cap.where(cap>0)
    book=ratio.where(ratio>0)*me
    anchors=pd.PeriodIndex([f'{t.year if t.month>=7 else t.year-1}-07' for t in me.index],freq='M')
    # Reindex entire snapshots: an unavailable book value in July stays missing.
    carried=book.reindex(anchors);carried.index=me.index
    with np.errstate(divide='ignore',invalid='ignore'):
        return np.log(carried/me)
