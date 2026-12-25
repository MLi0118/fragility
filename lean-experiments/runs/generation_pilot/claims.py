"""Treat visible mathematical claims as proposals rather than fixed proof steps."""
from exits import *
def sketch(r):
    lines=r['body'].splitlines()
    text=[];seen=set()
    # Extract even nested propositions. Re-prove in the outer context.
    for line in lines:
        code=line.strip().split('--')[0].strip()
        if re.fullmatch(r'(?:r?intro|intros) [\w₀-₉ ]+',code) and line.startswith('  ') and not line.startswith('   '):
            text.append('  try '+code)
        match=re.match(r'have\s+([\w₀-₉]+)\s*:\s*(.+?)\s*:=',code)
        if not match:continue
        name,claim=match.groups()
        if claim in seen or len(claim)>160 or len(seen)>=6 or claim.count('(')!=claim.count(')'):continue
        seen.add(claim)
        text.append('  try\n    have '+name+' : '+claim+' := by\n      solve | assumption | rfl | positivity | ring | norm_num | omega | linarith | nlinarith')
    if not text:return '  '+close()
    return '\n'.join(text)+'\n  all_goals ('+close()+')'
def stream():
    for m,r in groups():yield m,0,r,'sketch',sketch(r)
    for m,t,r in collect():yield m,t,r,'sketch',sketch(r)
if __name__=='__main__':batch('claims',stream(),3)
