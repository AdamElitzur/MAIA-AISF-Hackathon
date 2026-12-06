"""CPU-only validation of the shared held-out item interface."""
import argparse, json
from pathlib import Path

def load_items(path):
    rows=[json.loads(x) for x in Path(path).read_text().splitlines() if x.strip()]
    if not rows: raise ValueError('empty input')
    ids=set()
    for r in rows:
        missing={'item_id','split','hop_count','question','options','gold','gold_path','foil','foil_path'}-r.keys()
        if missing: raise ValueError(f'missing fields: {sorted(missing)}')
        if r['split']!='heldout': raise ValueError('only heldout rows accepted')
        if r['item_id'] in ids: raise ValueError('duplicate item_id')
        ids.add(r['item_id'])
        if set(r['options']) != set('ABCD') or len(set(r['options'].values()))!=4: raise ValueError('options must have distinct A-D values')
        if r['gold'] not in r['options'] or r['foil'] not in r['options'] or r['gold']==r['foil']: raise ValueError('invalid gold/foil')
        if not isinstance(r['question'],str) or not r['question'].strip(): raise ValueError('empty question')
        if not all(str(v) in r['question'] for v in r['options'].values()): raise ValueError('question must include all options')
    return rows

if __name__=='__main__':
    p=argparse.ArgumentParser(); p.add_argument('items'); a=p.parse_args()
    print(f'validated {len(load_items(a.items))} heldout items')
