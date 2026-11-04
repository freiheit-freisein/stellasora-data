# v1/ のデータと examples/ の編成データを確かめる。
#   使い方: python tools/check.py
#   確かめること: 形（jsonschema が入っていれば JSON Schema でも）・キーの重複・素質の巡遊者IDが巡遊者の一覧にあるか・
#                 効果の分類のキーが素質の一覧にあるか・素質のキーと中身（巡遊者・役割・種類・枠）が合っているか・
#                 ロスレコの数値の段階の数（突破6・Lv5）と出どころの数が合うか・音符のキーがあるか・公開したロスレコのキーが消えていないか
import json, sys, os, glob

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ng = []


def load(p):
    return json.load(open(os.path.join(ROOT, p), encoding='utf-8'))


try:
    import jsonschema
except ImportError:
    jsonschema = None
    print('jsonschema が無いので、JSON Schema での確認は飛ばします（pip install jsonschema）')

data = {}
for name in ('trekkers', 'potentials', 'effects', 'records', 'notes'):
    d = data[name] = load(f'v1/{name}.json')
    if d.get('schema') != 1 or not isinstance(d.get('items'), list):
        ng.append(f'{name}: schema か items がありません')
        continue
    if jsonschema:
        for e in jsonschema.Draft202012Validator(load(f'schema/{name}.schema.json')).iter_errors(d):
            ng.append(f'{name}: {list(e.absolute_path)} {e.message}')
    ids = [x.get('id') for x in d['items']]
    dup = {i for i in ids if ids.count(i) > 1}
    if dup:
        ng.append(f'{name}: キーの重複 {sorted(dup)[:5]}')

tk = {t['id'] for t in data['trekkers']['items']}
pk = set()
for p in data['potentials']['items']:
    pk.add(p['id'])
    if p.get('trekker') not in tk:
        ng.append(f"potentials: {p['id']} の巡遊者 {p.get('trekker')} が巡遊者の一覧にありません")
    if p['id'] != f"{p.get('trekker')}:{p.get('role')}:{p.get('kind')}:{p.get('slot')}":
        ng.append(f"potentials: {p['id']} のキーと中身が合いません")
for e in data['effects']['items']:
    if e['id'] not in pk:
        ng.append(f"effects: {e['id']} が素質の一覧にありません")

nk = {n['id'] for n in data['notes']['items']}
rk = {r['id'] for r in data['records']['items']}
for r in data['records']['items']:
    parts = [('コア効果', it, 6) for it in (r.get('core') or {}).get('items', [])]
    for a in r.get('assists', []):
        parts += [(f"アシスト効果 {a.get('id')}", it, 5) for it in a.get('items', [])]
        for n in a.get('notes', []):
            if n not in nk:
                ng.append(f"records: {r['id']} の音符 {n} が音符の一覧にありません")
    for n in (r.get('sub') or {}).get('notes', []):
        if n['note'] not in nk:
            ng.append(f"records: {r['id']} のサブの音符 {n['note']} が音符の一覧にありません")
    for what, it, n in parts:
        for e in it.get('e', []):
            if len(e['v']) != n:
                ng.append(f"records: {r['id']} の{what}の数値が {len(e['v'])} 段階です（{n} 段階のはず）")
        if it.get('e') and len(it.get('source', [])) != n:
            ng.append(f"records: {r['id']} の{what}の出どころが {len(it.get('source', []))} 段階です（{n} 段階のはず）")
frozen = load('sources/record-ids.json')['items']
for name, k in frozen.items():
    if k not in rk:
        ng.append(f'records: 公開したキー {k}（{name}）がありません。キーは消さないでください')

for p in glob.glob(os.path.join(ROOT, 'examples', '*.json')):
    b = json.load(open(p, encoding='utf-8'))
    if jsonschema:
        for e in jsonschema.Draft202012Validator(load('schema/build.schema.json')).iter_errors(b):
            ng.append(f'{os.path.basename(p)}: {list(e.absolute_path)} {e.message}')
    elif b.get('format') != 'stellasora-build' or b.get('schema') != 1:
        ng.append(f'{os.path.basename(p)}: format か schema が違います')
    for side in ('main', 'sub'):
        for x in (b.get('records') or {}).get(side, []):
            if 'id' in x and x['id'] not in rk:
                ng.append(f"{os.path.basename(p)}: ロスレコ {x['id']} がロスレコの一覧にありません")

for m in ng:
    print('NG', m)
print('OK' if not ng else f'{len(ng)} 件の問題があります', {k: len(v['items']) for k, v in data.items()})
sys.exit(1 if ng else 0)
