"""Exercise the installed APK through Android UI and collect native evidence."""
import hashlib
import json
import re
import shutil
import sqlite3
import time
from datetime import datetime
from pathlib import Path
from xml.etree import ElementTree as ET
from android_device import *


def find_text(text):
    for _ in range(10):
        tree=dump()
        for n in tree.iter('node'):
            if n.get('text')==text or n.get('content-desc')==text:return n
        adb('shell','input','swipe',360,1250,360,450,350);time.sleep(.4)
    raise RuntimeError('Missing UI text: '+text)


def tap_node(n):
    a,b,c,d=map(int,re.findall(r'\d+',n.get('bounds')));adb('shell','input','tap',(a+c)//2,(b+d)//2);time.sleep(.5)


def tap(text):tap_node(find_text(text))


def fill(label,value):
    tap(label);adb('shell','input','keycombination',113,29);adb('shell','input','text',value);adb('shell','input','keyevent',4);time.sleep(.3)


def start():
    adb('shell','am','force-stop',PKG);adb('shell','am','start','-n',PKG+'/.presentation.core.MainActivity');time.sleep(2)


def configure():
    start();adb('shell','input','tap',444,1495);time.sleep(.7);tap('Количество измерений')
    tree=dump();edits=[n for n in tree.iter('node') if n.get('class')=='android.widget.EditText']
    tap_node(edits[0]);adb('shell','input','text','3');adb('shell','input','keyevent',66);time.sleep(.6)
    adb('shell','input','keyevent',4);time.sleep(.3);adb('shell','input','keyevent',4);start()
    tap('Внешняя фильтрация');tap('Описание');time.sleep(.5)
    for value in ['4','5','6','8']:
        tree=dump();edits=[n for n in tree.iter('node') if n.get('class')=='android.widget.EditText']
        tap_node(edits[0]);adb('shell','input','text',value);adb('shell','input','keyevent',66);time.sleep(.3)
    adb('shell','input','keyevent',4);start()


def db_snapshot():
    folder=ROOT/'deliverables/_render/native_db';folder.mkdir(parents=True,exist_ok=True)
    for suffix in ['', '-wal','-shm']:
        raw=adb('exec-out','run-as',PKG,'cat','databases/app_database'+suffix,binary=True,check=False)
        if raw:(folder/('history.sqlite3'+suffix)).write_bytes(raw)
    conn=sqlite3.connect(folder/'history.sqlite3');conn.row_factory=sqlite3.Row
    rows=[dict(x) for x in conn.execute('select * from external_result_history order by id')];conn.close();return rows


def main():
    configure();start();screenshot('android_main.png');tap('Внешняя фильтрация');tap('Новый расчёт');tap('Подтвердить')
    assert any('Заполните' in (n.get('text') or '') for n in dump().iter('node'))
    screenshot('android_error.png')
    adb('shell','input','swipe',360,400,360,1300,400);time.sleep(.4)
    for label,value in [('Введите P атм. (Па)','101325'),('Введите Р среды (Па)','-250'),('Введите t среды (°C)','120'),('Введите t асп. (°C)','20'),('Введите P реом. (Па)','1500'),('Введите V1 (м/с)','8'),('Введите V2 (м/с)','10'),('Введите V3 (м/с)','12')]:fill(label,value)
    screenshot('android_input.png');tap('Подтвердить');time.sleep(1)
    find_text('Средняя скорость');screenshot('android_result.png');tap('Сохранить результат');time.sleep(1)
    start();before=db_snapshot();assert before
    latest=before[-1];assert abs(latest['selectedVp']-12.808)<.02;assert latest['firstSuitableDiameter']==6
    apk=ROOT/'app/build/outputs/apk/debug/app-debug.apk'
    linuxapk='/mnt/'+str(apk).replace(':','').replace('\\','/')[0].lower()+str(apk).replace('\\','/')[2:]
    adb('install','-r',linuxapk);start();after=db_snapshot();assert before==after
    # Native bottom navigation: history icon at 720x1600, same device used for video.
    adb('shell','input','tap',300,1495);time.sleep(1);assert any(n.get('text')=='История вычислений' for n in dump().iter('node'))
    screenshot('android_history.png');tap('Сохранить');time.sleep(2)
    paths=adb('shell','find','/sdcard/Download/TipReports','-name','*.xlsx').splitlines();assert paths, 'APK did not create an XLSX'
    exportpath=paths[-1];(ROOT/'deliverables/Пример_расчёта.xlsx').write_bytes(adb('exec-out','cat',exportpath,binary=True))
    tap('Внешняя фильтрация');time.sleep(.5);screenshot('android_history_expanded.png')
    target=ROOT/'deliverables/EmissionProbe-1.1.0-debug.apk';shutil.copy2(apk,target)
    unit=[];instrumented=[]
    for xml in (ROOT/'app/build/test-results/testDebugUnitTest').glob('TEST-*.xml'):
        tree=ET.parse(xml).getroot()
        assert int(tree.get('failures','0'))==0 and int(tree.get('errors','0'))==0
        unit.extend(x.get('name') for x in tree.findall('testcase'))
    for xml in (ROOT/'app/build/outputs/androidTest-results/connected/debug').rglob('*.xml'):
        try:tree=ET.parse(xml).getroot()
        except ET.ParseError:continue
        tests=list(tree.iter('testcase'))
        for t in tests:assert not t.findall('failure')
        instrumented.extend(t.get('name') for t in tests)
    logs=adb('logcat','-d','-t','1500')
    (ROOT/'deliverables/evidence/android_logcat.txt').write_text(logs,encoding='utf-8')
    evidence={'checked_at':datetime.now().astimezone().isoformat(),'platform':'Native Android APK',
      'package':PKG,'version':'1.1.0','device':'EmissionProbe_API35','api':adb('shell','getprop','ro.build.version.sdk'),
      'unit_tests':len(unit),'unit_test_names':unit,'instrumented_tests':len(instrumented),'instrumented_test_names':instrumented,
      'apk_bytes':target.stat().st_size,'apk_sha256':hashlib.sha256(target.read_bytes()).hexdigest(),
      'validation_error':'PASS','external_mean':latest['srznach'],'selected_tip':latest['firstSuitableDiameter'],'selected_flow':latest['selectedVp'],
      'history_after_restart':'PASS','history_after_reinstall':'PASS','records_preserved':len(after),
      'xlsx_device_path':exportpath,'xlsx_bytes':(ROOT/'deliverables/Пример_расчёта.xlsx').stat().st_size,'status':'PASS'}
    (ROOT/'deliverables/evidence/android.json').write_text(json.dumps(evidence,ensure_ascii=False,indent=2),encoding='utf-8');print(json.dumps(evidence,ensure_ascii=False,indent=2))


if __name__=='__main__':main()
