"""Record the installed native APK with Android screenrecord, narration and captions."""
import array
import json
import subprocess
import time
import wave
from pathlib import Path
import imageio_ffmpeg
from android_native_check import start,tap,fill,find_text
from android_device import adb,screenshot,ROOT,ADB,PKG

OUT=ROOT/'deliverables';STAGE=OUT/'_render'
SCENES=[
 ('Android APK · EmissionProbe 1.1.0','На экране установлено нативное Андроид приложение Эмишн Проб. Это реальная работа А П К на эмуляторе Андроид пятнадцать.'),
 ('01 / Нативная форма расчёта','Откроем внешнюю фильтрацию и новый расчёт. Число измерений и доступные наконечники уже настроены в приложении.'),
 ('02 / Проверка неполного ввода','Сначала отправим пустую форму. Приложение сообщает об ошибке и остаётся на экране ввода. Пустой результат не создаётся.'),
 ('03 / Измеренные параметры','Заполняем атмосферное давление, давление газа, температуры и разрежение. Затем вводим скорости восемь, десять и двенадцать метров в секунду. Все единицы указаны в самой форме. Данные обрабатывает расчётное ядро приложения, без сайта и сервера.'),
 ('04 / Результат в APK','Средняя скорость равна десяти метрам в секунду. Подобран наконечник шесть миллиметров, расход — около двенадцати целых восьмидесяти одной сотой литра в минуту. Расчёт показан на нативном экране Андроид.'),
 ('05 / Room-история после перезапуска','Сохраняем результат и перезапускаем приложение. История остаётся в локальной базе Рум. Открываем общий раздел истории и видим сохранённую запись.'),
 ('06 / Excel из Android Downloads','Нажимаем сохранение отчёта. Приложение создаёт настоящий файл Эксель в папке загрузок Андроид. Файл извлечён из эмулятора и включён в итоговый комплект.'),
 ('07 / Воспроизводимый результат','Запись можно раскрыть и проверить исходные параметры. Продемонстрирован полный путь в Андроид приложении: ввод, проверка, расчёт, локальная история и Эксель. А П К, видео и протоколы доступны в комплекте.')
]


def prepare():
    STAGE.mkdir(exist_ok=True)
    (STAGE/'narration.json').write_text(json.dumps([{'caption':a,'speech':b} for a,b in SCENES],ensure_ascii=False),encoding='utf-8')


def record():
    durations=[]
    for i in range(len(SCENES)):
        with wave.open(str(STAGE/f'voice{i:02}.wav'),'rb') as w:durations.append(w.getnframes()/w.getframerate()+.8)
    start();time.sleep(.5)
    proc=subprocess.Popen(['wsl','-e',ADB,'shell','screenrecord','--bit-rate','5000000','--time-limit','180','/sdcard/emissionprobe-native.mp4'],stdout=subprocess.PIPE,stderr=subprocess.PIPE)
    time.sleep(1);begin=time.perf_counter();starts=[];ends=[]
    def scene(i,action):
        starts.append(time.perf_counter()-begin);action();remain=durations[i]-(time.perf_counter()-begin-starts[-1])
        if remain>0:time.sleep(remain)
        ends.append(time.perf_counter()-begin)
    scene(0,lambda:screenshot('android_main.png'))
    scene(1,lambda:(tap('Внешняя фильтрация'),tap('Новый расчёт')))
    scene(2,lambda:(tap('Подтвердить'),screenshot('android_error.png')))
    def enter():
        adb('shell','input','swipe',360,400,360,1350,400)
        for label,value in [('Введите P атм. (Па)','101325'),('Введите Р среды (Па)','-250'),('Введите t среды (°C)','120'),('Введите t асп. (°C)','20'),('Введите P реом. (Па)','1500'),('Введите V1 (м/с)','8'),('Введите V2 (м/с)','10'),('Введите V3 (м/с)','12')]:fill(label,value)
    scene(3,enter)
    def result():
        tap('Подтвердить');time.sleep(1);find_text('Средняя скорость');adb('shell','input','swipe',360,1300,360,760,350);time.sleep(.5);screenshot('android_result.png')
    scene(4,result)
    def history():
        tap('Сохранить результат');start();adb('shell','input','tap',300,1495);time.sleep(.5);screenshot('android_history.png')
    scene(5,history)
    def export():
        tap('Сохранить');time.sleep(1)
        paths=adb('shell','find','/sdcard/Download/TipReports','-name','*.xlsx').splitlines()
        assert paths
        (OUT/'Пример_расчёта.xlsx').write_bytes(adb('exec-out','cat',paths[-1],binary=True))
    scene(6,export)
    scene(7,lambda:(tap('Внешняя фильтрация'),screenshot('android_history_expanded.png')))
    adb('shell','pkill','-INT','screenrecord',check=False);proc.communicate(timeout=15)
    (STAGE/'native-raw.mp4').write_bytes(adb('exec-out','cat','/sdcard/emissionprobe-native.mp4',binary=True))
    def stamp(t):
        n=round(t*1000);return f'{n//3600000:02}:{n//60000%60:02}:{n//1000%60:02},{n%1000:03}'
    srt=[];audio=array.array('h');rate=22050
    for i,((caption,_),st,en) in enumerate(zip(SCENES,starts,ends)):
        srt.append(f'{i+1}\n{stamp(st+1)} --> {stamp(en+1)}\n{caption}\n')
        while len(audio)<round((st+1)*rate):audio.append(0)
        with wave.open(str(STAGE/f'voice{i:02}.wav'),'rb') as w:audio.frombytes(w.readframes(w.getnframes()))
    (STAGE/'native-captions.srt').write_text('\n'.join(srt),encoding='utf-8')
    with wave.open(str(STAGE/'native-voice.wav'),'wb') as w:w.setparams((1,2,rate,0,'NONE','not compressed'));w.writeframes(audio.tobytes())
    ff=imageio_ffmpeg.get_ffmpeg_exe()
    cmd=[ff,'-y','-i','native-raw.mp4','-i','native-voice.wav','-vf',"pad=iw:ih+80:0:0:color=0x153d34,subtitles=native-captions.srt:force_style='FontName=Arial,FontSize=8,Outline=0,Alignment=2,MarginV=5'",'-c:v','libx264','-preset','fast','-crf','22','-pix_fmt','yuv420p','-c:a','aac','-b:a','128k','-movflags','+faststart',str(OUT/'Демонстрация_MVP.mp4')]
    subprocess.run(cmd,cwd=STAGE,stdout=subprocess.DEVNULL,stderr=subprocess.PIPE,check=True)
    subprocess.run([ff,'-y','-ss',str(starts[4]+3),'-i',str(OUT/'Демонстрация_MVP.mp4'),'-frames:v','1',str(OUT/'assets/android_video_poster.png')],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,check=True)
    data={'platform':'Native Android APK','source':'Android adb shell screenrecord; actual installed com.calculation.tipcalculation',
          'duration_seconds':ends[-1]+1,'starts_seconds':starts,'captions':[x[0] for x in SCENES],
          'narration':'Synthetic Russian voice: Microsoft Irina Desktop'}
    (OUT/'evidence/video.json').write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf-8');print(json.dumps(data,ensure_ascii=False))


if __name__=='__main__':
    import sys
    {'prepare':prepare,'record':record}[sys.argv[1]]()
