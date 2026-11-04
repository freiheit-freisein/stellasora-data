# 計算ツール（stellasora-calc）の data/shared/potentials.json から、このリポジトリの v1/ のファイルを作る。
#   使い方: python tools/import_calc.py [../stellasora-calc/data/shared/potentials.json]
#   出力: v1/trekkers.json（巡遊者）・v1/potentials.json（素質の名前・枠・数値）・v1/effects.json（素質の効果の分類）
# Wiki の文章（text_ja・terms_ja・text_en、効果の分類で読めなかった文 unclassified）は、配るデータに入れない（docs の方針）。
import json, sys, datetime, os

SRC = sys.argv[1] if len(sys.argv) > 1 else os.path.join('..', 'stellasora-calc', 'data', 'shared', 'potentials.json')
d = json.load(open(SRC, encoding='utf-8'))
today = datetime.date.today().isoformat()
LICENSE = 'CC-BY-4.0'


def clean(o):
    """値が無い項目（None・空の配列・False）は書かない"""
    return {k: v for k, v in o.items() if not (v is None or v is False or v == [] or v == '')}   # 0 は残す


def pid(p):
    # 素質のキー: 巡遊者ID:役割:種類:枠（枠はゲームの素質プリセットコードの中の順。名前が変わっても変わらない）
    return f"{p['trekker_id']}:{p['role']}:{p['kind']}:{p['slot']}"


def head(source):
    return {'schema': 1, 'updated': today, 'license': LICENSE, 'source': source}


trekkers = [clean({'id': t['id'], 'ja': t['ja'], 'en': t['en'], 'element': t.get('element'), 'rarity': t.get('rarity'), 'class': t.get('role')}) for t in d['trekkers']]
trekkers.sort(key=lambda t: t['id'])

pots, effs = [], []
for p in d['potentials']:
    i = pid(p)
    nums = p.get('nums_en')
    pots.append(clean({
        'id': i, 'trekker': p['trekker_id'], 'role': p['role'], 'kind': p['kind'], 'group': p.get('grp'), 'order': p.get('ui_order'), 'slot': p['slot'],
        'ja': p.get('name_ja'), 'en': p.get('name_en'),
        'tier': p.get('type'),
        'nums': {'values': nums, 'source': 'wiki_en'} if nums else None,
    }))
    e = p.get('effects') or {}
    effs.append(clean({'id': i, 'status': e.get('status'), 'e': e.get('e') or [], 'off': e.get('off'), 'note': e.get('note'), 'method': e.get('verified')}))
    if 'e' not in effs[-1]:
        effs[-1]['e'] = []

pots.sort(key=lambda p: (p['trekker'], p['role'], p['kind'] != 'core', p['slot']))
order = {p['id']: n for n, p in enumerate(pots)}
effs.sort(key=lambda e: order[e['id']])

src_names = {'trekkers': 'プリセット共有サイト（ID・名前）、英語Wiki（属性・レア度・クラス）',
             'potentials': 'プリセット共有サイト（ID・枠・名前）、英語Wiki（nums）',
             'effects': 'stellasora-calc（計算ツール）の効果の分類'}
os.makedirs('v1', exist_ok=True)
for name, items in (('trekkers', trekkers), ('potentials', pots), ('effects', effs)):
    out = head(src_names[name]) | {'items': items}
    with open(os.path.join('v1', name + '.json'), 'w', encoding='utf-8', newline='\n') as f:
        f.write('{\n')
        for k in ('schema', 'updated', 'license', 'source'):
            f.write(f'  {json.dumps(k)}: {json.dumps(out[k], ensure_ascii=False)},\n')
        f.write('  "items": [\n')
        f.write(',\n'.join('    ' + json.dumps(x, ensure_ascii=False, separators=(',', ':')) for x in items))
        f.write('\n  ]\n}\n')
    print(name, len(items))
