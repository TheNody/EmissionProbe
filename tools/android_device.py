"""ADB helpers for actual native APK inspection, screenshots and recording."""
import json
import re
import subprocess
import time
from pathlib import Path
from xml.etree import ElementTree as ET

ROOT=Path(__file__).resolve().parents[1]
ADB='/opt/android-sdk-emissionprobe/platform-tools/adb'
PKG='com.calculation.tipcalculation'


def adb(*args, binary=False, check=True):
    result=subprocess.run(['wsl','-e',ADB,*map(str,args)],capture_output=True,check=check)
    return result.stdout if binary else result.stdout.decode('utf-8',errors='replace').strip()


def screenshot(name):
    path=ROOT/'deliverables/assets'/name
    path.write_bytes(adb('exec-out','screencap','-p',binary=True));return path


def dump():
    adb('shell','uiautomator','dump','/sdcard/emissionprobe-ui.xml')
    return ET.fromstring(adb('exec-out','cat','/sdcard/emissionprobe-ui.xml'))


def click_text(text, exact=True):
    root=dump()
    for node in root.iter('node'):
        value=node.get('text','') or node.get('content-desc','')
        if (value==text if exact else text in value):
            x1,y1,x2,y2=map(int,re.findall(r'\d+',node.get('bounds')))
            adb('shell','input','tap',(x1+x2)//2,(y1+y2)//2);time.sleep(.6);return
    raise RuntimeError('No Android UI node: '+text)


def nodes():return [(n.get('text'),n.get('content-desc'),n.get('class'),n.get('bounds')) for n in dump().iter('node') if n.get('text') or n.get('content-desc')]


if __name__=='__main__':
    screenshot('android_main.png');print(json.dumps(nodes(),ensure_ascii=False,indent=2))
