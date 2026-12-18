from pathlib import Path
import json
from playwright.sync_api import sync_playwright
R=Path(__file__).resolve().parents[3]; U=R/'models/ui'; results=[]
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=__import__('shutil').which('chromium'),headless=True,args=['--no-sandbox']); p=b.new_page(viewport={'width':820,'height':920},device_scale_factor=1); errors=[];p.on('pageerror',lambda e: errors.append(str(e)));p.set_content((U/'prototype.html').read_text());
 def wait(s):p.wait_for_selector(f'#app[data-screen="{s}"]')
 def click(id,s):p.locator('#'+id).click();wait(s)
 def setmode(m):p.evaluate('(v)=>document.querySelector("#mode").value=v',m)
 def reset():p.evaluate('reset()');wait('plan')
 def shot(name):p.locator('main').screenshot(path=str(U/(name+'.png')))
 def check(name,condition):assert condition,name;results.append(name)
 def gen():click('generate','basket')
 def alt():click('alternatives','alts');p.locator('input[name=offer]').check();click('continue','confirm')
 shot('E1-plan');p.locator('#generate').click();wait('loading');shot('E2-loading');wait('basket');shot('E3-basket');check('UC03: 80 руб., версия 1','80,00' in p.locator('#app').inner_text() and 'версия 1' in p.locator('#app').inner_text());click('alternatives','alts');shot('E4-alternatives');p.locator('input[name=offer]').check();click('continue','confirm');shot('E5-confirm');p.locator('#qty').fill('2');click('apply','loading');wait('confirm');shot('E5-rule-violation');check('UC06: отказ при 2 упаковках, старый черновик',p.evaluate('basket.version===1 && basket.totalKop===8000'));p.locator('#qty').fill('1');click('apply','loading');wait('basket');shot('E3-success');check('UC06: 90 руб., версия 2',p.evaluate('basket.version===2 && basket.totalKop===9000'));click('refresh','basket');check('GET: версия 2',p.evaluate('basket.version===2'))
 reset();gen();setmode('empty');click('alternatives','alts');shot('E4-empty');check('Пустой список имеет возврат',p.locator('#continue').count()==0);click('back','basket');
 reset();setmode('NO_SOLUTION');click('generate','loading');wait('recovery');shot('E6-no-solution');check('Нет решения, без черновика',p.evaluate('basket===null'));click('backplan','plan');
 reset();setmode('TIMEOUT');click('generate','loading');wait('recovery');shot('E6-timeout');check('Тайм-аут решателя, явный повтор',p.locator('#retry').count()==1);click('backplan','plan');
 reset();setmode('unknown');click('generate','loading');wait('recovery');shot('E6-unknown-post');click('backplan','plan');check('POST неизвестен: повтор блокирован',p.locator('#generate').count()==0);
 reset();gen();alt();setmode('unknown');click('apply','loading');wait('recovery');shot('E6-unknown-patch');click('read','basket');check('PATCH неизвестен: GET показывает v2',p.evaluate('basket.version===2'))
 reset();gen();alt();setmode('CONFLICT');click('apply','loading');wait('recovery');shot('E6-conflict');click('read','basket');check('Конфликт: чтение, не повтор PATCH',p.evaluate('basket.version===1'))
 reset();gen();alt();setmode('STALE');click('apply','loading');wait('recovery');shot('E6-stale');check('Просроченная цена: новый расчёт', 'Сформируйте новую корзину' in p.locator('#app').inner_text());click('backplan','plan');
 reset();gen();alt();p.locator('#qty').fill('0');p.locator('#apply').click();check('Невалидное количество блокирует отправку',p.evaluate('screen==="confirm" && !pending'));click('cancel','alts');click('back','basket');check('Отмена не меняет корзину',p.evaluate('basket.version===1'))
 reset();p.set_viewport_size({'width':375,'height':812});check('375 px: горизонтального переполнения нет',p.evaluate('document.documentElement.scrollWidth <= innerWidth'));p.keyboard.press('Tab');check('Tab: фокус на кнопке',p.evaluate('document.activeElement.tagName==="BUTTON"'));p.keyboard.press('Enter');wait('basket');check('Enter: формирование доступно с клавиатуры',p.evaluate('basket.version===1'));check('Размер основных целей ≥44 px',p.evaluate('[...document.querySelectorAll("main button")].every(e=>e.getBoundingClientRect().height>=44)'));check('Нет JS-ошибок',not errors);b.close()
(R/'specs/ui/prototype-checks.json').write_text(json.dumps({'status':'локальная проверка браузерного прототипа; не юзабилити с людьми и не проверка HTTP','passed':len(results),'checks':results},ensure_ascii=False,indent=2)); print(len(results),results)
