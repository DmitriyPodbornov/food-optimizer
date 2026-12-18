"""Executable SQLite storage prototype; not an HTTP API or PostgreSQL test."""
from pathlib import Path
import sqlite3,json,uuid,itertools,datetime
D=Path(__file__).resolve().parent
DB=D/'basket_demo.sqlite3'; ids=json.loads((D/'fixture_ids.json').read_text()); now='2026-12-17T10:00:00Z'
def connect(path=':memory:'):
 c=sqlite3.connect(path,isolation_level=None); c.row_factory=sqlite3.Row;c.execute('PRAGMA foreign_keys=ON'); return c
def init(c):
 c.executescript((D/'schema_sqlite.sql').read_text());c.executescript((D/'seed.sql').read_text())
def fetch(c,sql,args=()): return [dict(r) for r in c.execute(sql,args)]
def assert_eq(a,b):
 assert a==b,(a,b)
def totals(c,b):return fetch(c,'SELECT version,total_kop,position_count,valid_until FROM v_basket_totals WHERE basket_id=?',(b,))[0]
def state(c,b):return (totals(c,b),fetch(c,'SELECT * FROM positions WHERE basket_id=? ORDER BY id',(b,)))
def owned(c,b,owner):return c.execute('SELECT b.*,p.owner_id,p.budget_kop FROM baskets b JOIN plans p ON p.id=b.plan_id WHERE b.id=? AND p.owner_id=?',(b,owner)).fetchone()
def validate(c,b,clock):
 row=c.execute('SELECT b.plan_id,b.snapshot_id,t.* FROM baskets b JOIN v_basket_totals t ON t.basket_id=b.id WHERE b.id=?',(b,)).fetchone()
 if not row or row['position_count']==0:return 'RULE_VIOLATION'
 if row['valid_until'] is None or row['valid_until']<=clock:return 'STALE'
 if row['total_kop']>row['budget_kop']:return 'RULE_VIOLATION'
 bad=c.execute('''SELECT 1 FROM positions x JOIN v_offers o ON o.id=x.offer_id JOIN products pr ON pr.id=o.product_id JOIN stores s ON s.id=o.store_id JOIN plans p ON p.id=? WHERE x.basket_id=? AND (NOT o.available OR NOT pr.composition_verified OR s.region<>p.region OR (EXISTS(SELECT 1 FROM plan_stores ps WHERE ps.plan_id=p.id) AND NOT EXISTS(SELECT 1 FROM plan_stores ps WHERE ps.plan_id=p.id AND ps.store_id=s.id))) LIMIT 1''',(row['plan_id'],b)).fetchone()
 if bad:return 'DATA_UNAVAILABLE'
 bad=c.execute('''SELECT 1 FROM positions x JOIN offers o ON o.id=x.offer_id JOIN products pr ON pr.id=o.product_id JOIN restrictions r ON r.plan_id=? AND r.mandatory WHERE x.basket_id=? AND ((r.kind='CATEGORY' AND r.value=pr.category) OR (r.kind='INGREDIENT' AND EXISTS(SELECT 1 FROM product_ingredients i WHERE i.product_id=pr.id AND i.value=r.value))) LIMIT 1''',(row['plan_id'],b)).fetchone()
 if bad:return 'RULE_VIOLATION'
 needs=fetch(c,'''SELECT n.min_grams,COALESCE((SELECT SUM(x.packs*pr.pack_grams) FROM positions x JOIN offers o ON o.id=x.offer_id JOIN products pr ON pr.id=o.product_id WHERE x.basket_id=? AND pr.category=n.category),0) AS actual FROM needs n WHERE n.plan_id=?''',(b,row['plan_id']))
 if not needs or any(n['actual']<n['min_grams'] for n in needs):return 'RULE_VIOLATION'
 return 'OK'
def replace(c,b,owner,pos,offer,packs,version,clock=now,fail=False):
 # BEGIN IMMEDIATE serializes prototype writers. PostgreSQL uses SELECT FOR UPDATE / conditional update.
 c.execute('BEGIN IMMEDIATE')
 try:
  old=owned(c,b,owner)
  if old is None:res='NOT_FOUND'
  elif old['version']!=version or old['status']!='DRAFT':res='CONFLICT'
  elif type(packs)!=int or packs<=0:res='INVALID_SELECTION'
  else:
   chosen=c.execute('SELECT o.price_kop FROM snapshot_offers so JOIN offers o ON o.id=so.offer_id WHERE so.snapshot_id=? AND so.offer_id=?',(old['snapshot_id'],offer)).fetchone()
   existing=c.execute('SELECT id FROM positions WHERE id=? AND basket_id=?',(pos,b)).fetchone()
   if not chosen or not existing:res='INVALID_SELECTION'
   else:
    cur=c.execute("UPDATE baskets SET version=version+1,calculated_at=? WHERE id=? AND version=? AND status='DRAFT'",(clock,b,version))
    if cur.rowcount!=1:res='CONFLICT'
    else:
     c.execute('UPDATE positions SET offer_id=?,packs=?,unit_price_kop=? WHERE id=? AND basket_id=?',(offer,packs,chosen[0],pos,b))
     if fail:raise sqlite3.OperationalError('Injected write failure after update')
     check=validate(c,b,clock);res='SAVED' if check=='OK' else check
  c.execute('COMMIT' if res=='SAVED' else 'ROLLBACK');return res
 except sqlite3.Error:
  c.execute('ROLLBACK');return 'STORAGE_ERROR'
def generate_demo(c,owner,plan):
 # Tiny fixture only: one category, exhaustive integer pack enumeration, max counts from budget.
 # General multi-category optimization stays in IBasketOptimizer, not implemented here.
 p=c.execute('SELECT * FROM plans WHERE owner_id=? AND id=?',(owner,plan)).fetchone(); assert p
 need=c.execute('SELECT min_grams FROM needs WHERE plan_id=? AND category=?',(plan,'крупы')).fetchone()[0]
 eligible=fetch(c,json.loads((D/'queries.json').read_text())['Q3_candidates'])
 # query is fixture-specific; positive prices and verified source are assumed for this test.
 eligible=[e for e in eligible if e['price_kop']>0 and e['price_kop']<=p['budget_kop']]
 choices=[]
 for packs in itertools.product(*(range(p['budget_kop']//e['price_kop']+1) for e in eligible)):
  cost=sum(k*e['price_kop'] for k,e in zip(packs,eligible));grams=sum(k*e['pack_grams'] for k,e in zip(packs,eligible))
  if grams>=need and cost<=p['budget_kop']:choices.append((cost,packs))
 cost,packs=min(choices); b=str(uuid.uuid5(uuid.NAMESPACE_URL,'generated-basket')); snap=str(uuid.uuid5(uuid.NAMESPACE_URL,'generated-snapshot'))
 c.execute('BEGIN IMMEDIATE')
 try:
  c.execute('INSERT INTO catalog_snapshots VALUES(?,?,?)',(snap,now,1));c.execute('INSERT INTO snapshot_offers SELECT ?,offer_id FROM snapshot_offers WHERE snapshot_id=?',(snap,ids['snap1']))
  c.execute('INSERT INTO baskets VALUES(?,?,?,?,?,?)',(b,plan,snap,1,'DRAFT',now))
  for k,e in zip(packs,eligible):
   if k:
    offer=c.execute('SELECT o.id FROM offers o JOIN products p ON p.id=o.product_id WHERE p.name=? AND o.price_kop=?',(e['product'],e['price_kop'])).fetchone()[0]
    c.execute('INSERT INTO positions VALUES(?,?,?,?,?,?)',(str(uuid.uuid4()),b,snap,offer,k,e['price_kop']))
  assert_eq(validate(c,b,now),'OK');c.execute('COMMIT')
 except: c.execute('ROLLBACK');raise
 return totals(c,b)
# Actual working file, kept pristine; independent isolated tests use copies initialized from seed.
if DB.exists():DB.unlink()
c=connect(DB);init(c)
results={k:fetch(c,q) for k,q in json.loads((D/'queries.json').read_text()).items()}
assert_eq(c.execute('PRAGMA integrity_check').fetchone()[0],'ok');assert_eq(fetch(c,'PRAGMA foreign_key_check'),[]);c.close()
(P:=D/'query_results.json').write_text(json.dumps(results,ensure_ascii=False,indent=2))
log=[]
def test(name,description,fn):
 c=connect();init(c)
 try:
  detail=fn(c);log.append({'id':name,'test':description,'status':'PASS','actual':str(detail)})
 except Exception as e:log.append({'id':name,'test':description,'status':'FAIL','actual':repr(e)})
 finally:c.close()
b=ids['basket1'];own=ids['alice'];pos=ids['pos1'];s=ids['snap1']
def rejection(c,offer,packs,want,clock=now,fail=False,version=1,owner=own):
 before=state(c,b);actual=replace(c,b,owner,pos,ids[offer],packs,version,clock,fail);assert_eq(actual,want);assert_eq(state(c,b),before);return f'{actual}; v1 / 8000 коп., без изменений'
def fk(c,sql,args):
 try:c.execute(sql,args)
 except sqlite3.IntegrityError as e:return 'IntegrityError: '+str(e)
 raise AssertionError('Expected constraint failure')
def successful(c):
 assert_eq(replace(c,b,own,pos,ids['b'],1,1),'SAVED');t=totals(c,b);assert_eq((t['version'],t['total_kop'],t['valid_until']),(2,9000,'2026-12-17T18:00:00Z'));return 'SAVED; v2 / 9000 коп.; срок 18:00 UTC'
def stale_version(c):
 successful(c);before=state(c,b);assert_eq(replace(c,b,own,pos,ids['a'],2,1),'CONFLICT');assert_eq(state(c,b),before);return 'SAVED → CONFLICT; v2 / 9000 коп.'
def gen(c):
 t=generate_demo(c,own,ids['plan1']);assert_eq((t['version'],t['total_kop'],t['position_count']),(1,8000,1));return 'v1 / 8000 коп. / 2 упаковки овсянки'
test('DB01','Целостность и внешние ключи',lambda c:(assert_eq(c.execute('PRAGMA integrity_check').fetchone()[0],'ok'),assert_eq(fetch(c,'PRAGMA foreign_key_check'),[]),'ok; 0 нарушений')[-1])
test('DB02','UC-03: создание из тестового снимка',gen)
test('DB03','UC-06: допустимая замена',successful)
test('DB04','Недостаточный вес: 1×500 г',lambda c:rejection(c,'a',1,'RULE_VIOLATION'))
test('DB05','Превышение бюджета',lambda c:rejection(c,'f',1,'RULE_VIOLATION'))
test('DB06','Запрещённый ингредиент',lambda c:rejection(c,'c',1,'RULE_VIOLATION'))
test('DB07','Непроверенный состав',lambda c:rejection(c,'d',1,'DATA_UNAVAILABLE'))
test('DB08','Просроченная цена',lambda c:rejection(c,'e',1,'STALE'))
test('DB09','Предложение вне снимка',lambda c:rejection(c,'outside',1,'INVALID_SELECTION'))
test('DB10','Повтор записи с устаревшей версией',stale_version)
test('DB11','Чужая корзина',lambda c:rejection(c,'b',1,'NOT_FOUND',owner=ids['bob']))
test('DB12','Искусственный сбой после обновления',lambda c:rejection(c,'b',1,'STORAGE_ERROR',fail=True))
test('DB13','CHECK: ноль упаковок',lambda c:fk(c,'UPDATE positions SET packs=0 WHERE id=?',(pos,)))
test('DB14','FK: цена позиции не из предложения',lambda c:fk(c,'UPDATE positions SET unit_price_kop=1 WHERE id=?',(pos,)))
test('DB15','FK: предложение отсутствует в снимке',lambda c:fk(c,'UPDATE positions SET offer_id=?,unit_price_kop=? WHERE id=?',(ids['outside'],7500,pos)))
test('DB16','FK: чужой снимок позиции',lambda c:fk(c,'UPDATE positions SET snapshot_id=? WHERE id=?',(ids['snap2'],pos)))
test('DB17','Граница срока цены (равно validUntil)',lambda c:rejection(c,'b',1,'STALE',clock='2026-12-17T18:00:00Z'))
def stale_other(c):
 # Isolate expiration: both initial and candidate totals fit the enlarged fixture budget.
 c.execute('UPDATE plans SET budget_kop=20000 WHERE id=?',(ids['plan1'],))
 c.execute('UPDATE positions SET packs=1 WHERE id=?',(pos,))
 c.execute('INSERT INTO positions VALUES(?,?,?,?,?,?)',(str(uuid.uuid4()),b,s,ids['e'],1,6000))
 before=state(c,b);actual=replace(c,b,own,pos,ids['b'],1,1);assert_eq(actual,'STALE');assert_eq(state(c,b),before);return 'STALE; другая позиция просрочена; rollback'
def confirmed(c):
 c.execute("UPDATE baskets SET status='CONFIRMED' WHERE id=?",(b,));before=state(c,b);assert_eq(replace(c,b,own,pos,ids['b'],1,1),'CONFLICT');assert_eq(state(c,b),before);return 'CONFLICT; CONFIRMED неизменна'
test('DB18','Проверка срока всех остающихся позиций',stale_other)
test('DB19','Подтверждённая корзина не редактируется',confirmed)
(D/'test_results.json').write_text(json.dumps(log,ensure_ascii=False,indent=2));(D/'test_results.txt').write_text('\n'.join(f"{r['id']} {r['status']} | {r['test']} | {r['actual']}" for r in log)+'\n')
print('\n'.join(f"{r['id']} {r['status']}: {r['actual']}" for r in log));print('SQLite',sqlite3.sqlite_version,'PASS',sum(r['status']=='PASS' for r in log),'/',len(log)); assert all(r['status']=='PASS' for r in log)
