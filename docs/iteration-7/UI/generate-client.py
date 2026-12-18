"""Small deterministic generator for this exact OpenAPI 3.0 subset. No network."""
import json, pathlib, yaml
P=pathlib.Path(__file__).parent
s=yaml.safe_load((P/'openapi-v1.yaml').read_text())
def ts(t):
 if '$ref' in t:return t['$ref'].split('/')[-1]
 if 'enum' in t:return ' | '.join(json.dumps(x) for x in t['enum'])
 if t.get('type')=='array':return 'Array<'+ts(t['items'])+'>'
 return {'string':'string','integer':'number','number':'number','boolean':'boolean','object':'Record<string, unknown>'}[t['type']]
a=['// GENERATED from openapi-v1.yaml; do not edit.','// HTTP errors are returned as ErrorDto; network failure is unknown for writes.','export type HttpResult<T> = {ok: true; status: number; data:T} | {ok:false; status:number; error:ErrorDto};']
for n,t in s['components']['schemas'].items():
 a.append('export interface '+n+' {')
 for k,v in t.get('properties',{}).items():a.append('  '+k+('' if k in t.get('required',[]) else '?')+': '+ts(v)+';')
 a.append('}')
a+=['export class GeneratedBasketClient {','  constructor(private readonly token: () => string, private readonly base = "/api/v1") {}','  private async request<T>(path:string,method:string,body?:unknown):Promise<HttpResult<T>> {','    const controller = new AbortController();','    const timer = setTimeout(()=>controller.abort(), 13000);','    try {','      const r=await fetch(this.base+path,{method,signal:controller.signal,headers:{Authorization:`Bearer ${this.token()}`, ...(body===undefined?{}:{"Content-Type":"application/json"})},body:body===undefined?undefined:JSON.stringify(body)});','      const data:unknown=await r.json();','      return r.ok?{ok:true,status:r.status,data:data as T}:{ok:false,status:r.status,error:data as ErrorDto};','    } finally {clearTimeout(timer);}','  }']
for path,methods in s['paths'].items():
 for m,o in methods.items():
  if m not in ('get','post','patch','put','delete'):continue
  params=[p['name']+': '+ts(p['schema']) for p in o.get('parameters',[]) if p['in']=='path']
  body=o.get('requestBody',{}).get('content',{}).get('application/json',{}).get('schema')
  if body:params.append('body: '+ts(body))
  pth=path
  import re
  pth=re.sub(r'\{(\w+)\}',r'${encodeURIComponent(\1)}',pth)
  success=next(v for k,v in o['responses'].items() if str(k).startswith('2'))
  rt=ts(success['content']['application/json']['schema'])
  a.append(f'  {o["operationId"]}({", ".join(params)}):Promise<HttpResult<{rt}>> {{return this.request<{rt}>(`{pth}`,"{m.upper()}"'+(',body' if body else '')+');}')
a.append('}');(P/'generated-client.ts').write_text('\n'.join(a)+'\n')
