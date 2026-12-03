import sys, pathlib, tempfile, threading, time
from playwright.sync_api import sync_playwright
from werkzeug.serving import make_server
root=pathlib.Path(__file__).resolve().parents[1]
base=pathlib.Path(tempfile.mkdtemp(prefix='upload-screens-'))
print('Снимки проверки:', base)
sys.path.insert(0,str(root))
from app import app
with tempfile.TemporaryDirectory() as tmp, sync_playwright() as pw:
 app.config['UPLOAD_DIR']=pathlib.Path(tmp)
 server=make_server('127.0.0.1',0,app,threaded=True)
 threading.Thread(target=server.serve_forever,daemon=True).start()
 br=pw.chromium.launch(executable_path=r'C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe',headless=True)
 pg=br.new_page(viewport={'width':1000,'height':780},device_scale_factor=1)
 pg.goto(f'http://127.0.0.1:{server.server_port}')
 def shot(k): pg.locator('main').screenshot(path=str(base/(k+'.png')))
 def choose(name,b): pg.locator('input').set_input_files({'name':name,'mimeType':'application/octet-stream','buffer':b})
 def send(): pg.locator('button').click()
 def until(s): pg.get_by_text(s,exact=True).wait_for(timeout=30000)
 shot('ready')
 choose('Конспект.txt',b'abc');until('Разрешены только PDF, PNG и JPEG.')
 choose('Чертёж.png',b'plain content');send();until('Содержимое файла не соответствует расширению.');shot('error')
 cdp=pg.context.new_cdp_session(pg)
 cdp.send('Network.enable')
 cdp.send('Network.emulateNetworkConditions',{'offline':False,'latency':40,'downloadThroughput':10000000,'uploadThroughput':300000})
 data=b'%PDF-'+bytes(2*1024*1024)
 choose('Учебный проект.pdf',data);send()
 pg.wait_for_function("document.querySelector('progress').value>0 && document.querySelector('progress').value<100")
 shot('progress')
 until('Файл сохранён');shot('success')
 assert any(p.read_bytes()==data for p in pathlib.Path(tmp).iterdir())
 pg.evaluate('''() => { const send = XMLHttpRequest.prototype.send; XMLHttpRequest.prototype.send = function(body) { window.activeUpload = this; return send.call(this,body); }; }''')
 choose('Обрыв.pdf',data);send()
 pg.wait_for_function("document.querySelector('progress').value>0 && document.querySelector('progress').value<100")
 pg.evaluate('window.activeUpload.abort()')
 until('Нет подтверждения сервера. Проверьте соединение.')

 assert len(list(pathlib.Path(tmp).iterdir()))==1
 br.close();server.shutdown()
 print('Browser pass: selection, extension, server rejection, retry, intermediate progress, save, interrupted upload')
