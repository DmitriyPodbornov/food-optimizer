// GENERATED from openapi-v1.yaml; do not edit.
// HTTP errors are returned as ErrorDto; network failure is unknown for writes.
export type HttpResult<T> = {ok: true; status: number; data:T} | {ok:false; status:number; error:ErrorDto};
export interface GenerateRequest {
  planId: string;
}
export interface ReplaceRequest {
  expectedVersion: number;
  offerId: string;
  packs: number;
}
export interface Position {
  id: string;
  offerId: string;
  productId: string;
  productName: string;
  storeId: string;
  packs: number;
  unitPriceKop: number;
}
export interface BasketDto {
  id: string;
  version: number;
  status: "DRAFT" | "CONFIRMED";
  positions: Array<Position>;
  totalKop: number;
  validUntil: string;
}
export interface Alternative {
  offerId: string;
  productId: string;
  productName: string;
  storeId: string;
  packGrams: number;
  priceKop: number;
  validUntil: string;
}
export interface AlternativesDto {
  basketId: string;
  positionId: string;
  version: number;
  candidates: Array<Alternative>;
}
export interface ErrorDto {
  code: "MALFORMED_JSON" | "INVALID_PATH" | "UNAUTHENTICATED" | "FORBIDDEN" | "NOT_FOUND" | "CONFLICT" | "STALE" | "UNSUPPORTED_MEDIA_TYPE" | "INVALID_INPUT" | "INVALID_PLAN" | "NO_SOLUTION" | "INVALID_SELECTION" | "RULE_VIOLATION" | "INVALID_CANDIDATE" | "INTERNAL_ERROR" | "DATA_UNAVAILABLE" | "TIMEOUT" | "STORAGE_ERROR";
  details: string;
}
export class GeneratedBasketClient {
  constructor(private readonly token: () => string, private readonly base = "/api/v1") {}
  private async request<T>(path:string,method:string,body?:unknown):Promise<HttpResult<T>> {
    const controller = new AbortController();
    const timer = setTimeout(()=>controller.abort(), 13000);
    try {
      const r=await fetch(this.base+path,{method,signal:controller.signal,headers:{Authorization:`Bearer ${this.token()}`, ...(body===undefined?{}:{"Content-Type":"application/json"})},body:body===undefined?undefined:JSON.stringify(body)});
      const data:unknown=await r.json();
      return r.ok?{ok:true,status:r.status,data:data as T}:{ok:false,status:r.status,error:data as ErrorDto};
    } finally {clearTimeout(timer);}
  }
  generateBasket(body: GenerateRequest):Promise<HttpResult<BasketDto>> {return this.request<BasketDto>(`/baskets`,"POST",body);}
  getBasket(basketId: string):Promise<HttpResult<BasketDto>> {return this.request<BasketDto>(`/baskets/${encodeURIComponent(basketId)}`,"GET");}
  listAlternatives(basketId: string, positionId: string):Promise<HttpResult<AlternativesDto>> {return this.request<AlternativesDto>(`/baskets/${encodeURIComponent(basketId)}/positions/${encodeURIComponent(positionId)}/alternatives`,"GET");}
  replacePosition(basketId: string, positionId: string, body: ReplaceRequest):Promise<HttpResult<BasketDto>> {return this.request<BasketDto>(`/baskets/${encodeURIComponent(basketId)}/positions/${encodeURIComponent(positionId)}`,"PATCH",body);}
}
