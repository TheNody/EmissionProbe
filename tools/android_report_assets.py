"""Draw native architecture and arrange unaltered actual Android screenshots."""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont

ROOT=Path(__file__).resolve().parents[1];A=ROOT/'deliverables/assets'
def font(n,b=False):return ImageFont.truetype('C:/Windows/Fonts/'+('arialbd.ttf' if b else 'arial.ttf'),n)
im=Image.new('RGB',(2200,850),'#f3f6f0');d=ImageDraw.Draw(im)
d.text((70,45),'Нативное Android-приложение / MVVM + Clean Architecture',font=font(43,True),fill='#173f36')
items=[(65,210,460,'Compose UI',['Формы и Navigation','Ввод / результат','Солдаткин']),
 (570,210,460,'ViewModel + Hilt',['StateFlow / состояния','Вызовы use cases','Додонов, Солдаткин']),
 (1075,210,460,'Domain use cases',['Валидация / расчёт','Геометрия / статистика','Игнашев']),
 (1580,210,550,'Data / Room',['Репозитории и DAO','SQLite: история v6','Чекмарёв'])]
for i,(x,y,w,title,lines) in enumerate(items):
 d.rounded_rectangle((x,y,x+w,y+250),radius=22,fill='white',outline='#adc5b1',width=3);d.text((x+22,y+24),title,font=font(31,True),fill='#173f36')
 for k,line in enumerate(lines):d.text((x+22,y+85+k*43),line,font=font(25),fill='#5c7862')
 if i<3:d.line((x+w,y+120,x+w+42,y+120),fill='#5c8f68',width=6);d.polygon([(x+w+42,y+120),(x+w+25,y+110),(x+w+25,y+130)],fill='#5c8f68')
d.rounded_rectangle((1075,565,2130,735),radius=22,fill='#dcebdc');d.text((1100,590),'Excel exporter → MediaStore → Downloads/TipReports',font=font(29,True),fill='#173f36');d.text((1100,650),'Чекмарёв: файл XLSX   /   Быконя: тесты и проверки',font=font(25),fill='#5c7862');d.line((1850,460,1850,565),fill='#5c8f68',width=5)
d.text((70,630),'Один Android-процесс.\nРасчёт и данные работают локально.',font=font(28),fill='#5c7862');im.save(A/'android_architecture.png')
canvas=Image.new('RGB',(1600,1300),'#f3f6f0');draw=ImageDraw.Draw(canvas)
for i,(name,label) in enumerate([('android_main.png','Главный экран'),('android_result.png','Результат расчёта'),('android_history.png','Room-история')]):
 photo=Image.open(A/name).convert('RGB');photo.thumbnail((485,1120));x=30+i*525;canvas.paste(photo,(x,80));draw.text((x,25),label,font=font(25,True),fill='#173f36')
canvas.save(A/'android_screens.png')
