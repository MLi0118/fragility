"""Costs in half units. Strings denote the next role, integers a final hit bit."""
PRICE={'A':2,'S':1,'T':1,'B':2}
def next_step(y,coin):
    if None in y.values():return 1  # any required unknown consumes a hit
    if 'A' not in y:return 'A'
    if 'S' not in y:return 'S'
    if y['A'] and y['S']:return 0
    if not (y['A'] or y['S']):
        if 'T' not in y:return 'T'
        if not y['T']:return 0
        return 'B' if 'B' not in y else int(not y['B'])
    if 'B' not in y:return 'B'
    if y['B']:return 0
    if coin:return 1
    return 'T' if 'T' not in y else int(not y['T'])

def charge(d):return sum(PRICE[r] for r in d)
def decision(hits,clean,spent):
    assert hits+clean<=805 and spent<=3300
    if clean>=789:return 'certified'
    if hits>16:return 'inconclusive_hits'
    if 3300-spent<3:return 'inconclusive_budget'
    return 'continue'
