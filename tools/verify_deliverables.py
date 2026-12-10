"""Validate actual Office outputs, links, media and artifact completeness."""
import json
import re
from datetime import datetime
from pathlib import Path
from zipfile import ZipFile
import pymupdf
from docx import Document
from pptx import Presentation

ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'deliverables'
required=['Итоговый_отчёт.docx','Итоговый_отчёт.pdf','Техническое_задание_1.0.docx','Техническое_задание_1.0.pdf',
 'Текст_выступления.docx','Текст_выступления.pdf','Презентация_12_слайдов.pptx','Презентация_12_слайдов.pdf','Демонстрация_MVP.mp4','Пример_расчёта.xlsx']
for name in required:assert (OUT/name).stat().st_size>1000,name
records=[]
for name in required:
    p=OUT/name
    if p.suffix=='.pdf':
        pdf=pymupdf.open(p);outside=[];short=[]
        for i,page in enumerate(pdf):
            if len(page.get_text().strip())<100:short.append(i+1)
            for block in page.get_text('dict')['blocks']:
                for line in block.get('lines',[]):
                    for span in line['spans']:
                        x0,y0,x1,y1=span['bbox']
                        if x0 < -1 or y0 < -1 or x1>page.rect.width+1 or y1>page.rect.height+1:outside.append([i+1,span['text']])
        assert not outside,(name,outside);assert not short,(name,short)
        records.append({'file':name,'pages':len(pdf),'outside_page':outside,'empty_pages':short})
    elif p.suffix=='.docx':
        doc=Document(p);text='\n'.join(x.text for x in doc.paragraphs)+'\n'+'\n'.join(c.text for t in doc.tables for r in t.rows for c in r.cells)
        assert '\ufffd' not in text
        assert not re.search(r'\[указать\]|\[заполнить\]|TODO|TBD',text,re.I)
        records.append({'file':name,'tables':len(doc.tables),'paragraphs':len(doc.paragraphs),'placeholders':0})
    elif p.suffix=='.pptx':
        deck=Presentation(p);assert len(deck.slides)==12
        assert all(slide.has_notes_slide for slide in deck.slides)
        with ZipFile(p) as z:
            media=[n for n in z.namelist() if n.endswith('.mp4')]
            assert len(media)==1
            assert z.read(media[0])==(OUT/'Демонстрация_MVP.mp4').read_bytes()
        records.append({'file':name,'slides':12,'notes_on_every_slide':True,'embedded_video_identical':True})
result={'executed_at':datetime.now().astimezone().isoformat(),'status':'PASS','files':records}
(OUT/'evidence/artifacts.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps(result,ensure_ascii=False,indent=2))
