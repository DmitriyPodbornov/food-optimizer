from pathlib import Path
import json, re, yaml, sqlite3
from jsonschema import Draft7Validator, FormatChecker, RefResolver
from fastapi.openapi.models import OpenAPI
P=Path(__file__).parent
class UniqueLoader(yaml.SafeLoader): pass
def mapping(loader,node,deep=False):
    out={}
    for k,v in node.value:
        key=loader.construct_object(k,deep=deep)
        assert key not in out, f'duplicate key: {key}'
        out[key]=loader.construct_object(v,deep=deep)
    return out
UniqueLoader.add_constructor(yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG,mapping)
spec=yaml.load((P/'openapi.yaml').read_text(),Loader=UniqueLoader)
assert spec['openapi']=='3.0.3'
OpenAPI.model_validate(spec)
assert json.loads((P/'openapi.json').read_text())==spec
refs=0
def walk(x):
    global refs
    if isinstance(x,dict):
        if '$ref' in x:
            r=x['$ref']; assert r.startswith('#/'); y=spec
            for k in r[2:].split('/'):y=y[k.replace('~1','/').replace('~0','~')]
            refs+=1
        for v in x.values():walk(v)
    elif isinstance(x,list):
        for v in x:walk(v)
walk(spec)
resolver=RefResolver.from_schema(spec); checker=FormatChecker()
def check(s,v): Draft7Validator(s,resolver=resolver,format_checker=checker).validate(v)
count=0; opids=set(); route_count=0; code_count=0
for path,methods in spec['paths'].items():
    for method,op in methods.items():
        route_count+=1; oid=op['operationId'];assert oid not in opids;opids.add(oid)
        assert set(re.findall(r'\{(.*?)\}',path))=={p['name'] for p in op.get('parameters',[]) if p['in']=='path' and p['required']}
        assert '401' in op['responses'] and '403' in op['responses'] and '404' in op['responses'] and '503' in op['responses']
        if 'requestBody' in op:
            c=op['requestBody']['content']['application/json'];check(c['schema'],c['example']);count+=1
        for status,r in op['responses'].items():
            c=r['content']['application/json'];
            if 'example' in c:check(c['schema'],c['example']);count+=1
            for name,e in c.get('examples',{}).items():
                assert name==e['value']['code'];check(c['schema'],e['value']);count+=1;code_count+=1
# Negative schema cases, independent of application semantics.
negative=[('GenerateRequest',{'planId':'x'}),('GenerateRequest',{'planId':'76f1b8ba-bef2-5103-b992-3ac9b9823291','ownerId':'x'}),('ReplaceRequest',{'expectedVersion':0,'offerId':'1a511380-479b-559b-82b5-9c83afe8cdc0','packs':1}),('ReplaceRequest',{'expectedVersion':1,'offerId':'1a511380-479b-559b-82b5-9c83afe8cdc0','packs':0}),('ReplaceRequest',{'expectedVersion':1,'offerId':'1a511380-479b-559b-82b5-9c83afe8cdc0','packs':10001}),('ReplaceRequest',{'expectedVersion':1,'offerId':'1a511380-479b-559b-82b5-9c83afe8cdc0','packs':1,'totalKop':0})]
for name,v in negative: assert not Draft7Validator({'$ref':'#/components/schemas/'+name},resolver=resolver,format_checker=checker).is_valid(v)
model=json.loads((P/'model-v1.3.json').read_text()); contracts=model['contracts']; n=0
for impl,port in model['realizations'].items():
    for method,sig in contracts[port].items(): assert contracts[impl][method]==sig
for calls in model['traces'].values():
    for cls,method in calls: assert method in contracts[cls]; n+=1
graph={}
for a,b in model['packageDependencies']: graph.setdefault(a,[]).append(b)
def visit(v,stack):
    assert v not in stack, 'cycle'
    for w in graph.get(v,[]):visit(w,stack|{v})
for v in graph: visit(v,set())
# Confirm names referenced in trace matrix against previous schema.
previous=json.loads((P/'previous-table-names.json').read_text())
for t in json.loads((P/'trace-tables.json').read_text()): assert t in previous,t
# Ensure all prior error codes appear in the write operations (except separate HTTP errors).
prior={'INVALID_INPUT','NOT_FOUND','INVALID_PLAN','DATA_UNAVAILABLE','NO_SOLUTION','TIMEOUT','INVALID_CANDIDATE','INVALID_SELECTION','RULE_VIOLATION','CONFLICT','STALE','STORAGE_ERROR'}
actual=set()
for p in spec['paths'].values():
    for k in ('post','patch'):
        if k in p:
            for r in p[k]['responses'].values():actual.update(r['content']['application/json'].get('examples',{}))
assert prior<=actual
result={'status':'PASS','operations':route_count,'refs':refs,'valid_examples':count,'error_examples':code_count,'negative_examples':len(negative),'interface_realizations':len(model['realizations']),'declared_call_targets':n,'cycle':'none','trace_tables':len(json.loads((P/'trace-tables.json').read_text())),'previous_error_codes':len(prior),'validator':'YAML unique keys; FastAPI OpenAPI model; JSON Schema Draft7 subset; project invariants','limitations':'Swagger Editor UI not run; not full normative OpenAPI validator; no running HTTP API; no PostgreSQL runtime test'}
(P/'validation-result.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)); print(json.dumps(result,ensure_ascii=False,indent=2))
