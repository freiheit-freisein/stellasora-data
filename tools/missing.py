# 足りないもの一覧（MISSING.md）を、v1/ のデータから作る。
#   使い方: python tools/missing.py
#   「ゲームの画面で確かめていない値」と「数値が入っていない効果」「並びがおかしい数値」を、撮るものが分かる形で書き出す。
import json, os, datetime
from collections import defaultdict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def load(name):
    return json.load(open(os.path.join(ROOT, 'v1', name + '.json'), encoding='utf-8'))['items']


EL_JA = {'Aqua': '水', 'Ventus': '風', 'Lux': '光', 'Ignis': '火', 'Terra': '地', 'Umbra': '闇'}
ROMAN = ['', 'I', 'II', 'III', 'IV', 'V', 'VI']


def odd(v):
    """数値の並びがおかしい（下がる・途中まで同じで急に増える・増え方が大きく違う）"""
    x = [a for a in v if a is not None]
    if len(x) < 3:
        return False
    d = [round(b - a, 9) for a, b in zip(x, x[1:])]
    if any(t < 0 for t in d):
        return True
    nz = [t for t in d if t > 0]
    if nz and len(nz) < len(d):
        return True
    return bool(nz) and max(nz) > 2 * min(nz) + 1e-9


def lv_text(ok, n, roman=False):
    """画面で確かめた段階を「I・VI」「1〜4」のように書く"""
    if not ok:
        return '—'
    if len(ok) == n:
        return 'すべて'
    f = (lambda i: ROMAN[i]) if roman else str
    if not roman and ok == list(range(ok[0], ok[-1] + 1)) and len(ok) > 2:
        return f'{ok[0]}〜{ok[-1]}'
    return '・'.join(f(i) for i in ok)


recs = load('records')
notes = load('notes')
pots = load('potentials')
effs = {e['id']: e for e in load('effects')}
trek = {t['id']: t for t in load('trekkers')}
problems_path = os.path.join(ROOT, 'sources', 'import-problems.txt')
problems = [l for l in open(problems_path, encoding='utf-8').read().splitlines() if l] if os.path.exists(problems_path) else []

rows, tot = [], defaultdict(int)
for r in recs:
    st = r.get('stats', [])
    game_st = [s for s in st if s.get('source') == 'game']
    st_txt = '突破' + ROMAN[game_st[0]['rank']] if game_st and game_st[0].get('rank') else ('確認済み' if game_st else '—')
    sub = r.get('sub')
    sub_txt = '確認済み' if sub and sub.get('source') == 'game' else ('—' if sub else 'データなし')
    core = (r.get('core') or {}).get('items', [])
    asst = r.get('assists', [])
    note = []
    if not core:
        note.append('コア効果のデータなし')
    core_ok = sorted({i + 1 for it in core for i, s in enumerate(it.get('source', [])) if s == 'game'})
    if core and all(i + 1 in core_ok for it in core if it.get('source') for i in range(6)) and core_ok == list(range(1, 7)):
        core_txt = 'すべて'
    else:
        core_txt = lv_text(core_ok, 6, True)
    a_txt = []
    for a in asst:
        ok = sorted({i + 1 for it in a['items'] for i, s in enumerate(it.get('source', [])) if s == 'game'})
        a_txt.append(f"{a['ja']} {lv_text(ok, 5)}")
        if not a.get('notes'):
            note.append(f"{a['ja']}：解放の音符が分からない")
    nomiss = sum(1 for it in core + [i for a in asst for i in a['items']] if it.get('missing'))
    if nomiss:
        note.append(f'数値のない効果 {nomiss}')
        tot['効果の数値がない'] += nomiss
    nodd = sum(1 for it in core + [i for a in asst for i in a['items']] for e in it.get('e', []) if odd(e['v']))
    if nodd:
        note.append(f'並びがおかしい数値 {nodd}')
        tot['並びがおかしい数値'] += nodd
    if not asst and r.get('rarity', 0) >= 4:
        note.append('アシスト効果のデータなし')
    tot['ロスレコ'] += 1
    tot['基礎ステータスを画面で確認'] += bool(game_st)
    tot['コア効果を全突破で確認'] += core_txt == 'すべて'
    tot['アシスト効果を全Lvで確認'] += bool(asst) and all(t.endswith('すべて') for t in a_txt)
    rows.append((EL_JA.get(r.get('element'), 'なし'), -(r.get('rarity') or 0), r['ja'], r['id'], r.get('rarity') or '?', st_txt, sub_txt, core_txt,
                 '<br>'.join(a_txt) or '—', '、'.join(note) or ''))
rows.sort(key=lambda x: (list(EL_JA.values()).index(x[0]) if x[0] in EL_JA.values() else 9, x[1], x[2]))

# 素質: 一覧の画面で見える Lv1・Lv6 を照らし合わせたものと、まだ画面の値が無い Lv2〜5・Lv7〜9
pt = defaultdict(lambda: [0, 0])
for p in pots:
    pt[p['trekker']][0] += 1
    if effs.get(p['id'], {}).get('method') == '確認済み':
        pt[p['trekker']][1] += 1

today = datetime.date.today().isoformat()
L = []
w = L.append
w('# 足りないもの一覧')
w('')
w(f'> 自動で作った一覧です（{today}、`python tools/missing.py`）。手で直さないでください。')
w('> ゲームの画面で確かめていない値と、数値が入っていないものを並べています。スクショを撮ってくれる方は、ここを見て「まだのもの」を撮ってください。')
w('')
w('## まとめ')
w('')
w('| 項目 | 数 |')
w('|---|---|')
w(f"| ロスレコ | {tot['ロスレコ']} |")
w(f"| 基礎ステータスを画面で確認したロスレコ | {tot['基礎ステータスを画面で確認']} |")
w(f"| コア効果を突破 I〜VI すべて画面で確認したロスレコ | {tot['コア効果を全突破で確認']} |")
w(f"| アシスト効果を Lv1〜5 すべて画面で確認したロスレコ | {tot['アシスト効果を全Lvで確認']} |")
w(f"| 数値が入っていない効果（ロスレコ） | {tot['効果の数値がない']} |")
w(f"| 並びがおかしい数値（ロスレコ。Wikiの読み違いの疑い） | {tot['並びがおかしい数値']} |")
w(f"| 素質 | {len(pots)}（Lv1・Lv6 を画面と照らし合わせたもの {sum(v[1] for v in pt.values())}、Lv2〜5・Lv7〜9 を画面で確かめたもの 0） |")
w(f"| 効果が分からない音符 | {sum(1 for n in notes if 'perLv' not in n)} |")
w('')
w('## 撮り方')
w('')
w('| 対象 | 画面 | 1回で撮れるもの |')
w('|---|---|---|')
w('| ロスレコのアシスト効果 | ロスレコの詳細の ◀▶ | Lv1〜5 をすべて（1つのアシストで5枚） |')
w('| ロスレコのコア効果・基礎ステータス | ロスレコの詳細 | 持っている突破の分だけ（ほかの突破は、その突破の人に頼む） |')
w('| ロスレコのサブの音符 | ロスレコの詳細（サブの効果） | すべて |')
w('| 素質 Lv1・Lv6 | 素質の一覧 | すべて |')
w('| 素質 Lv2〜5・Lv7〜9 | 星ノ塔の周回中の素質の画面 | そのとき出た素質のLv |')
w('| 音符 | 星ノ塔のバッグの「音符効果」 | すべて |')
w('')
w('## ロスレコ')
w('')
w('「—」はまだ画面で確かめていないもの。コア効果は突破（I〜VI）、アシスト効果は Lv（1〜5）。')
w('')
w('| 属性 | 名前 | キー | ★ | 基礎ステータス | サブの音符 | コア効果 | アシスト効果 | 気になるところ |')
w('|---|---|---|---|---|---|---|---|---|')
for x in rows:
    w(f'| {x[0]} | {x[2]} | `{x[3]}` | {x[4]} | {x[5]} | {x[6]} | {x[7]} | {x[8]} | {x[9]} |')
w('')
w('## 音符')
w('')
w('| 音符 | キー | 1Lvごとの効果 |')
w('|---|---|---|')
for n in notes:
    w(f"| {n['ja']} | `{n['id']}` | {'確認済み' if 'perLv' in n else '—'} |")
w('')
w('## 素質')
w('')
w('Lv2〜5・Lv7〜9 は、まだどれも画面で確かめていません（今の値は Wiki・補間・推定）。')
w('')
w('| 巡遊者 | ID | 素質の数 | Lv1・Lv6 を画面と照らし合わせたもの |')
w('|---|---|---|---|')
for tid in sorted(pt, key=lambda t: trek.get(t, {}).get('ja', '')):
    n, ok = pt[tid]
    w(f"| {trek.get(tid, {}).get('ja', '?')} | {tid} | {n} | {ok} |")
if problems:
    w('')
    w('## データを作るときに気になったところ')
    w('')
    for p in problems:
        w(f'- {p}')
open(os.path.join(ROOT, 'MISSING.md'), 'w', encoding='utf-8', newline='\n').write('\n'.join(L) + '\n')
print('MISSING.md', dict(tot))
