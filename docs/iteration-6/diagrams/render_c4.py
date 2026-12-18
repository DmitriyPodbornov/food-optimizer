from pathlib import Path
from xml.sax.saxutils import escape
import cairosvg
D=Path(__file__).parent
class Diagram:
 def __init__(self,w,h):
  self.w,self.h=w,h;self.a=[f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}"><rect width="100%" height="100%" fill="white"/><defs><marker id="a" markerWidth="10" markerHeight="8" refX="9" refY="4" orient="auto"><path d="M0 0 L9 4 L0 8 Z" fill="#475569"/></marker></defs>']
 def text(self,x,y,lines,fs=21,color='#17324A',bold=False,anchor='middle',step=None):
  if isinstance(lines,str):lines=lines.split('\n')
  step=step or fs*1.25
  for i,t in enumerate(lines):self.a.append(f'<text x="{x}" y="{y+i*step}" font-family="DejaVu Sans" font-size="{fs}" text-anchor="{anchor}" font-weight="{"bold" if bold else "normal"}" fill="{color}">{escape(t)}</text>')
 def bound(self,x,y,w,h,t):
  self.a.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="12" stroke="#0F766E" stroke-width="2.5" stroke-dasharray="9 6" fill="#F7FAFA"/>'); self.text(x+18,y+28,t,20,'#0F766E',True,'start')
 def box(self,x,y,w,h,title,typ,body='',kind='normal'):
  fill,stroke,fg={'normal':('#E6F3F1','#0F766E','#123047'),'core':('#0F766E','#0F766E','white'),'actor':('#DBEAFE','#2563EB','#123047'),'external':('#F1F5F9','#94A3B8','#123047')}[kind]
  self.a.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="9" stroke="{stroke}" stroke-width="2.5" fill="{fill}"/>')
  titles=title.split('\n'); self.text(x+w/2,y+30,titles,22,fg,True,step=25)
  yy=y+31+len(titles)*25; self.text(x+w/2,yy,typ,16,fg)
  if body:self.text(x+w/2,yy+27,body,18,fg,step=23)
 def arrow(self,pts,label='',lx=None,ly=None,fs=16):
  self.a.append('<polyline points="'+' '.join(f'{x},{y}' for x,y in pts)+'" fill="none" stroke="#475569" stroke-width="2.4" marker-end="url(#a)"/>')
  if label:self.text(lx,ly,label,fs,'#334155',False,step=fs*1.15)
 def save(self,name):
  text=''.join(self.a)+'</svg>';p=D/(name+'.svg');p.write_text(text);cairosvg.svg2png(bytestring=text.encode(),write_to=str(D/(name+'.png')),scale=1.6)
# Context 4 nodes, explicit edges.
g=Diagram(1400,510)
g.box(20,183,290,142,'Покупатель','[Person]','Задаёт план, получает\nи меняет корзину','actor')
g.box(510,158,380,190,'Оптимизация\nпродуктовой корзины','[Software System]','Подбор в рамках бюджета\nи пищевых ограничений','core')
g.box(1090,30,290,142,'Каталог магазинов','[External System]','Цены, акции, наличие','external')
g.box(1090,335,290,142,'Источник\nпищевых данных','[External System]','Состав, масса, категория','external')
g.arrow([(310,254),(510,254)],'Планирует покупки\nHTTPS',410,205,16)
g.arrow([(890,204),(990,204),(990,100),(1090,100)],'Предложения\nHTTPS / JSON',990,46,16)
g.arrow([(890,300),(990,300),(990,405),(1090,405)],'Состав\nHTTPS / JSON',990,442,16)
g.save('c4-l1')
# Containers. 4 internal containers and 2 externals.
g=Diagram(1500,650);g.bound(205,20,930,610,'Система оптимизации продуктовой корзины')
g.box(10,166,175,120,'Покупатель','[Person]','','actor')
g.box(240,150,245,154,'Веб-приложение','[React / TypeScript]','Настройки, корзина,\nошибки')
g.box(665,145,300,163,'Бизнес-бэкенд','[Node.js / NestJS]','ВИ, бизнес-правила,\nавторизация','core')
g.box(270,460,310,134,'База данных','[PostgreSQL]','Планы, снимки, корзины')
g.box(760,460,300,134,'Решатель','[Python]','Оптимизация без БД')
g.box(1200,38,280,140,'Каталог магазинов','[External System]','Цены, акции, наличие','external')
g.box(1200,330,280,140,'Источник состава','[External System]','Пищевые характеристики','external')
g.arrow([(185,226),(240,226)],'HTTPS',211,212,15)
g.arrow([(485,225),(665,225)],'REST\nHTTPS / JSON',575,182,16)
g.arrow([(965,185),(1080,185),(1080,108),(1200,108)],'Предложения\nHTTPS / JSON',1085,66,15)
g.arrow([(965,270),(1080,270),(1080,400),(1200,400)],'Состав\nHTTPS / JSON',1080,320,15)
g.arrow([(720,308),(720,380),(425,380),(425,460)],'SQL / TLS',550,368,17)
g.arrow([(900,308),(900,460)],'Внутренний\nHTTP / JSON',1000,383,16)
g.save('c4-l2')
# C4 component view. Runtime direction explicitly labelled.
g=Diagram(1500,700);g.bound(25,118,1450,444,'Бизнес-бэкенд NestJS [Container]')
g.box(20,8,325,94,'Веб-приложение','[Container]','','actor')
g.box(50,173,300,133,'HTTP API','[Component]','BasketController + AuthGuard')
g.box(560,173,350,133,'Прикладное ядро','[Component]','BasketService','core')
g.box(45,434,318,106,'Предметная модель','[Component]','Basket, Plan, BasketRules')
g.box(401,434,320,106,'Каталог','[Component]','CatalogGateway')
g.box(759,434,320,106,'Адаптер решателя','[Component]','BasketOptimizer')
g.box(1117,434,340,106,'Хранение','[Component]','PlanRepository / BasketRepository')
g.box(420,598,284,94,'Каталоги цен и состава','[External Systems]','','external')
g.box(775,598,285,94,'Python','[Container]','','actor')
g.box(1138,598,295,94,'PostgreSQL','[Container]','','actor')
g.arrow([(185,102),(185,173)],'REST HTTPS / JSON',302,139,15)
g.arrow([(350,239),(560,239)],'IBasketUseCases',455,225,17)
g.arrow([(620,306),(620,345),(204,345),(204,434)],'Правила и агрегаты',302,333,16)
g.arrow([(700,306),(700,373),(561,373),(561,434)],'ICatalogGateway',579,360,16)
g.arrow([(790,306),(790,399),(919,399),(919,434)],'IBasketOptimizer',928,386,16)
g.arrow([(870,306),(870,345),(1287,345),(1287,434)],'IPlanReader / IBasketRepository',1160,333,16)
g.arrow([(561,540),(561,598)],'HTTPS GET',650,580,15)
g.arrow([(919,540),(919,598)],'HTTP JSON',1000,580,15)
g.arrow([(1287,540),(1287,598)],'SQL / TLS',1375,580,15)
g.save('c4-l3')
