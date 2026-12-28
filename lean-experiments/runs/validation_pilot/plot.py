"""Small static figure drawn directly from the two paired outcome tables."""
from pathlib import Path
import csv
root=Path(__file__).resolve().parent
def rows(f):
    with (root/f).open() as s:return list(csv.DictReader(s))
def render():
    out=['<svg xmlns="http://www.w3.org/2000/svg" width="1060" height="525" viewBox="0 0 1060 525" role="img"><title>Live failed proofs by cut and paired recovery outcomes</title>','<rect width="1060" height="525" fill="#f9fafb"/>']
    def text(x,y,s,n=14,b=400,c='#183444',a='start'):
        out.append(f'<text x="{x}" y="{y}" font-family="DejaVu Sans, sans-serif" font-size="{n}" font-weight="{b}" fill="{c}" text-anchor="{a}">{s}</text>')
    text(32,42,'Earlier cuts leave more failures available for retry',25,700)
    text(32,70,'50 paired Workbook theorems per model   ·   Counts use the original attempt once per setting',15)
    text(32,116,'Model',14,700);text(198,116,'Cut',14,700,'#183444','end')
    text(244,116,'Live at cut and failed by horizon',15,700)
    text(760,116,'Only one policy recovered',15,700)
    purple='#6845ae';blue='#0e7377'
    text(244,139,'H = twice the cut',13,600,blue);text(420,139,'H = 1,536',13,600,purple)
    text(805,139,'Restart',13,600,'#183444','middle');text(945,139,'Two suffixes',13,600,'#183444','middle')
    for i,(row,col) in enumerate(zip(rows('fallback.csv'),rows('constant_horizon.csv'),strict=True)):
        assert (row['model'],row['cut'])==(col['model'],col['cut'])
        y=175+48*i+(12 if i>2 else 0)
        if i in [0,3]:text(32,y+4,['Goedel','DeepSeek'][i//3],16,700)
        text(198,y+4,row['cut'],15,500,'#183444','end')
        for val,tint,off in [(int(row['eligible']),blue,-13),(int(col['eligible_1536']),purple,2)]:
            out.append(f'<rect x="244" y="{y+off}" width="{val*12}" height="11" rx="3" fill="{tint}"/>')
            text(252+val*12,y+off+10,val,13,700,tint)
        for x,k in [(805,'restart_only_live'),(945,'reuse_only_live')]:
            text(x,y+5,row[k],18,700 if int(row[k]) else 400,'#183444' if int(row[k]) else '#73818a','middle')
        if i==2:out.append('<path d="M32 301H1025" stroke="#d8e3e9"/>')
    text(32,480,'Right columns compare policies on live failures with H = twice the cut. Ties are omitted.',14)
    text(32,503,'All worker timeouts count as unsolved. This development pilot does not certify a two-point margin.',14)
    (root/'opportunities.svg').write_text(''.join(out)+'</svg>')
if __name__=='__main__':render()
