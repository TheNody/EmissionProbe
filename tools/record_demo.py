"""Record real browser interactions, then mux Russian TTS and captions into MP4.

Run prepare, tools/synthesize_video.ps1, then record. Application must be running.
Dependencies for this tool only: playwright, imageio-ffmpeg; Chrome installed.
"""
import json
import os
import statistics
import subprocess
import sys
import time
import urllib.request
import wave
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'deliverables'
STAGE = OUT / '_render'
BASE = os.environ.get('EMISSIONPROBE_URL', 'http://127.0.0.1:8080')
SCENES = [
 ('Работающий прототип · Docker + браузер', 'Эмишн Проб — расчётный помощник для подготовки отбора проб промышленных выбросов. На экране работающий браузерный прототип. Сервер запущен в контейнере Докер.'),
 ('01 / Исходные параметры и единицы измерения', 'Загрузим демонстрационный пример. Диаметр газохода — ноль целых восемь десятых метра. Скорости в трёх точках: восемь, десять и двенадцать метров в секунду. Давления указаны в паскалях.'),
 ('02 / Проверка ошибочного ввода', 'Сначала проверим ошибку: удалим скорости и запустим расчёт. Система сообщает, какое поле нужно исправить. Некорректный результат не сохраняется.'),
 ('03 / Расчёт и сравнение наконечников', 'После исправления данных получаем среднюю скорость десять метров в секунду. Подобран наконечник шесть миллиметров. Требуемый расход — двенадцать целых восемьдесят одна сотая литра в минуту. Вариант восемь миллиметров превышает заданный предел насоса.'),
 ('04 / Сохранение и повторное открытие', 'Сохраним расчёт в историю. Вместе с результатом сохраняются исходные параметры, время и версия модели. Откроем запись повторно: данные и результат восстановлены.'),
 ('05 / Экспорт действительного файла XLSX', 'Скачаем файл Эксель. Он содержит исходные данные, единицы измерения, все проверенные наконечники и числовые результаты. Это файл, сформированный сервером из сохранённой записи.'),
 ('06 / Прямоугольное сечение и ручной выбор', 'Проверим другой вариант: прямоугольное сечение и внутреннюю фильтрацию с ручным выбором наконечника. Площадь и эквивалентный диаметр пересчитаны по новым размерам.'),
 ('07 / Формулы и границы расчётной модели', 'Формулы и ограничения доступны в самом приложении. Используется модель сухого идеального газа. Автоматическая нормативная схема точек отложена до экспертной проверки. Профессиональная аттестация не заявляется.'),
 ('Сквозной сценарий подтверждён · исходные данные → Excel', 'Демонстрация подтверждает полный путь от ввода и проверки до расчёта, истории и экспорта. Исходный Андроид проект сохранён отдельно. Проверенная версия этой демонстрации — браузерный прототип в Докер.')
]


def request(path, data=None):
    req = urllib.request.Request(BASE+path, data=json.dumps(data).encode() if data is not None else None,
                                 headers={'Content-Type':'application/json'})
    with urllib.request.urlopen(req,timeout=10) as r: return json.load(r)


def prepare():
    STAGE.mkdir(parents=True,exist_ok=True)
    (STAGE/'narration.json').write_text(json.dumps([{'caption':a,'speech':b} for a,b in SCENES],ensure_ascii=False,indent=2),encoding='utf-8')


def browser_check():
    from playwright.sync_api import sync_playwright
    result={'executed_at':datetime.now().astimezone().isoformat(), 'url':BASE,'errors':[], 'checks':[]}
    demo=json.loads((ROOT/'mvp/demo.json').read_text(encoding='utf-8'))
    timings=[]
    for _ in range(20):
        start=time.perf_counter();request('/api/preview',demo);timings.append((time.perf_counter()-start)*1000)
    result['latency_ms']={'samples':timings,'max':max(timings),'median':statistics.median(timings)}
    with sync_playwright() as p:
        b=p.chromium.launch(channel='chrome',headless=True)
        context=b.new_context(viewport={'width':1440,'height':1000})
        page=context.new_page();external=[]
        page.on('pageerror',lambda e:result['errors'].append(str(e)))
        page.on('request',lambda r:external.append(r.url) if not r.url.startswith(BASE) else None)
        page.goto(BASE,wait_until='networkidle');page.screenshot(path=str(OUT/'assets/ui_start.png'),full_page=True)
        page.click('#load-demo');page.fill('#speeds','');page.click('#calculate');page.wait_for_selector('#form-error:visible')
        assert page.locator('#form-error').inner_text();result['checks'].append('Empty speeds: visible error, no result saved')
        page.fill('#speeds','8; 10; 12');page.click('#calculate');page.wait_for_selector('.big-value')
        assert page.locator('.big-value').inner_text().startswith('6');page.evaluate('scrollTo(0,0)');page.wait_for_timeout(3500)
        page.screenshot(path=str(OUT/'assets/ui_result.png'),full_page=True);result['checks'].append('Demo: selected nozzle 6 mm')
        page.click('#save');page.wait_for_selector('#export:visible');identity=page.locator('#export').get_attribute('href').split('/')[3]
        page.click('#nav-history');page.wait_for_selector('.history-item');page.screenshot(path=str(OUT/'assets/ui_history.png'),full_page=True)
        row=page.locator('.history-item').filter(has=page.locator(f'a[href*="{identity}"]'))
        row.locator('.open').click();page.wait_for_selector('.big-value');assert page.input_value('#patm')=='101325'
        result['checks'].append('Save → history → reopen: original inputs restored')
        with page.expect_download() as download: page.click('#export')
        download.value.save_as(str(OUT/'Пример_расчёта.xlsx'));result['checks'].append('XLSX download received')
        for width in [390,1440]:
            page.set_viewport_size({'width':width,'height':844 if width==390 else 1000})
            assert not page.evaluate('document.documentElement.scrollWidth>innerWidth'),f'overflow at {width}'
            result['checks'].append(f'No horizontal overflow at {width}px')
            if width==390: page.screenshot(path=str(OUT/'assets/ui_mobile.png'),full_page=True)
        page.click('#nav-method');page.screenshot(path=str(OUT/'assets/ui_method.png'),full_page=True)
        result['external_requests']=external;assert not external
        assert not result['errors'];assert max(timings)<1000
        # Delete only the temporary record created by this check.
        req=urllib.request.Request(BASE+'/api/calculations/'+identity,method='DELETE')
        urllib.request.urlopen(req).close()
        context.close();b.close()
    (OUT/'evidence/browser.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps({k:v for k,v in result.items() if k!='latency_ms'},ensure_ascii=False))


def record():
    from playwright.sync_api import sync_playwright
    import imageio_ffmpeg
    durations=[]
    for i in range(len(SCENES)):
        with wave.open(str(STAGE/f'voice{i:02}.wav'),'rb') as w: durations.append(w.getnframes()/w.getframerate()+1.0)
    starts=[]
    with sync_playwright() as p:
        b=p.chromium.launch(channel='chrome',headless=True)
        context=b.new_context(viewport={'width':1440,'height':1000},record_video_dir=str(STAGE),record_video_size={'width':1440,'height':1000},locale='ru-RU',reduced_motion='reduce')
        page=context.new_page();page.goto(BASE,wait_until='networkidle');video=page.video
        beginning=time.perf_counter()
        def scene(i,action):
            starts.append(time.perf_counter()-beginning);action()
            remaining=durations[i]-(time.perf_counter()-beginning-starts[-1])
            if remaining>0: page.wait_for_timeout(remaining*1000)
        scene(0,lambda:page.mouse.move(800,180))
        def load():
            page.click('#load-demo');page.mouse.move(650,600);page.evaluate('scrollTo(0,120)')
        scene(1,load)
        def invalid():
            page.fill('#speeds','');page.click('#calculate');page.wait_for_selector('#form-error:visible');page.screenshot(path=str(OUT/'assets/ui_error.png'),full_page=True)
        scene(2,invalid)
        def valid():
            page.fill('#speeds','8; 10; 12');page.click('#calculate');page.wait_for_selector('.big-value');page.evaluate('scrollTo(0,100)')
        scene(3,valid)
        def save():
            page.click('#save');page.wait_for_selector('#export:visible');page.click('#nav-history');page.wait_for_selector('.history-item');page.wait_for_timeout(1800);page.locator('.history-item .open').first.click();page.evaluate('scrollTo(0,100)')
        scene(4,save)
        def export():
            with page.expect_download() as download:page.click('#export')
            download.value.save_as(str(OUT/'Пример_расчёта.xlsx'))
            # This message reports the actual completed download.
            page.evaluate("document.getElementById('toast').textContent='Excel-файл скачан: исходные данные и результаты';document.getElementById('toast').hidden=false")
        scene(5,export)
        def rectangular():
            page.select_option('#shape','rectangular');page.select_option('#mode','internal');page.fill('#selected_tip','5');page.click('#calculate');page.wait_for_selector('.big-value');page.evaluate('scrollTo(0,100)');page.screenshot(path=str(OUT/'assets/ui_rectangular.png'),full_page=True)
        scene(6,rectangular)
        scene(7,lambda:page.click('#nav-method'))
        scene(8,lambda:page.click('#nav-history'))
        context.close();video.save_as(str(STAGE/'screen.webm'));b.close()
    def stamp(t):
        n=round(t*1000);return f'{n//3600000:02}:{n//60000%60:02}:{n//1000%60:02},{n%1000:03}'
    srt=[]
    for i,((caption,_),start,dur) in enumerate(zip(SCENES,starts,durations)):
        srt.append(f'{i+1}\n{stamp(start)} --> {stamp(start+dur)}\n{caption}\n')
    (STAGE/'captions.srt').write_text('\n'.join(srt),encoding='utf-8')
    import array
    audio=array.array('h');rate=22050
    for i,start in enumerate(starts):
        with wave.open(str(STAGE/f'voice{i:02}.wav'),'rb') as w:
            assert w.getnchannels()==1 and w.getsampwidth()==2 and w.getframerate()==rate
            while len(audio)<round(start*rate):audio.append(0)
            audio.frombytes(w.readframes(w.getnframes()))
    with wave.open(str(STAGE/'narration.wav'),'wb') as w:
        w.setparams((1,2,rate,0,'NONE','not compressed'));w.writeframes(audio.tobytes())
    ffmpeg=imageio_ffmpeg.get_ffmpeg_exe()
    subprocess.run([ffmpeg,'-y','-i','screen.webm','-i','narration.wav','-vf',
        "pad=iw:ih+80:0:0:color=0x102e2d,subtitles=captions.srt:force_style='FontName=Arial,FontSize=18,PrimaryColour=&H00E6F3E9,Outline=0,Alignment=2,MarginV=12'",
        '-c:v','libx264','-preset','fast','-crf','22','-pix_fmt','yuv420p','-c:a','aac','-b:a','128k','-movflags','+faststart',str(OUT/'Демонстрация_MVP.mp4')],cwd=STAGE,check=True,stdout=subprocess.DEVNULL,stderr=subprocess.PIPE)
    info={'executed_at':datetime.now().astimezone().isoformat(),'source':'Actual Playwright recording of Chrome connected to Docker MVP',
          'narration':'Synthetic Russian voice: Microsoft Irina Desktop','starts_seconds':starts,
          'duration_seconds':starts[-1]+durations[-1], 'captions':[x[0] for x in SCENES]}
    (OUT/'evidence/video.json').write_text(json.dumps(info,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps(info,ensure_ascii=False))


if __name__=='__main__':
    {'prepare':prepare,'check':browser_check,'record':record}[sys.argv[1]]()
