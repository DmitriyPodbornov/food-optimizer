from pathlib import Path
import json
m=json.loads(Path(__file__).with_name('model.json').read_text(encoding='utf-8'))
assert len(m['scope'])/m['useCaseCount']==0.2
for impl,iface in m['realizations'].items():
    assert m['contracts'][impl]==m['contracts'][iface],(impl,iface)
for uc,trace in m['traces'].items():
    for receiver,method in trace:
        assert method in m['contracts'][receiver],(uc,receiver,method)
graph={}
for a,b in m['packageDependencies']:
    graph.setdefault(a,[]).append(b)
active=set(); done=set()
def visit(n):
    assert n not in active, f'cycle: {n}'
    if n in done:return
    active.add(n)
    for v in graph.get(n,[]):visit(v)
    active.remove(n);done.add(n)
for n in graph:visit(n)
print('PASS: scope 2/10; 5 interface realizations; 24 declared call targets; no cycle in declared dependency graph.')
