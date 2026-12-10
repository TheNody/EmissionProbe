"""Inventory all supplied files, extract Office/PDF text, audit legacy source."""
import hashlib
import json
import re
import subprocess
import sys
from collections import Counter
from pathlib import Path
from zipfile import ZipFile

ROOT=Path(__file__).resolve().parents[1]
WORK=ROOT.parent
OUT=ROOT/'deliverables/evidence'


def main():
    from docx import Document
    import pymupdf
    inventory=[];combined=[];images={}
    for folder in WORK.iterdir():
        if not folder.is_dir() or folder.name in ['EmissionProbe','_analysis','Итоговый комплект']:continue
        for path in sorted(folder.rglob('*')):
            if not path.is_file():continue
            data=path.read_bytes();record={'path':str(path.relative_to(WORK)),'bytes':len(data), 'sha256':hashlib.sha256(data).hexdigest()}
            suffix=path.suffix.lower();text=''
            if suffix=='.docx':
                d=Document(path);text='\n'.join([x.text for x in d.paragraphs]+[' | '.join(c.text for c in r.cells) for t in d.tables for r in t.rows]);record['tables']=len(d.tables)
                with ZipFile(path) as z:
                    media=[n for n in z.namelist() if n.startswith('word/media/')]
                    record['embedded_images']=len(media)
                    for n in media:
                        h=hashlib.sha256(z.read(n)).hexdigest();images.setdefault(h,[]).append(str(path.relative_to(WORK))+':'+n)
                record['hyperlinks']=[r.target_ref for r in d.part.rels.values() if 'hyperlink' in r.reltype]
            elif suffix=='.pdf':
                d=pymupdf.open(path);record['pages']=len(d);text='\n'.join(page.get_text() for page in d)
            elif suffix in ['.kt','.json','.txt','.md'] or path.name=='LICENSE':text=data.decode('utf-8-sig')
            record['extracted_chars']=len(text);inventory.append(record);combined.append(f'\nFILE {record["path"]}\n{text}')
    base='981e4d9c2d41673e0bd8951e16ddfa9a66a89227'
    tree=subprocess.check_output(['git','ls-tree','-r',base],cwd=ROOT,text=True,encoding='utf-8').splitlines()
    code=[];stats=Counter()
    for entry in tree:
        metadata,name=entry.split('\t',1)
        blob=metadata.split()[-1]
        suffix=Path(name).suffix.lower();stats[suffix or '(none)']+=1
        data=subprocess.check_output(['git','cat-file','blob',blob],cwd=ROOT)
        item={'path':name,'bytes':len(data),'sha256':hashlib.sha256(data).hexdigest()}
        if suffix in ['.kt','.kts','.toml','.xml','.md','.properties','.pro','.bat'] or Path(name).name in ['LICENSE','.gitignore','gradlew']:
            text=data.decode('utf-8',errors='replace');item['lines']=len(text.splitlines());item['todo_count']=len(re.findall(r'TODO|FIXME',text))
            item['declared_types']=re.findall(r'\b(?:class|interface|object)\s+(\w+)',text)
            combined.append(f'\nGIT {base}:{name}\n{text}')
        code.append(item)
    findings=[
      {'id':'А-01','file':'CalculateRoundSectionUseCase.kt','finding':'De = D / PI, but section 2.6 of GOST specifies De = D for a circle','status':'Legacy source retained; correct De = D in portable MVP'},
      {'id':'А-02','file':'GOSTMeasurementTable.kt','finding':'Diameter boundaries 200.01 etc leave fractional gaps; L/De inclusivity differs from scanned table','status':'Legacy normative lookup excluded from MVP'},
      {'id':'А-03','file':'GostKiTable.kt','finding':'95.35 and 91.43 raise symmetry/order questions; the same values appear in the scanned standard table','status':'No arbitrary correction; expert verification required'},
      {'id':'А-04','file':'CalculationCommon.kt; ExternalCalculationUseCase.kt','finding':'Unexplained coefficient 0.00245, pressure labels Pa, and mixed 273 / 273.2; traceable dimensional basis absent','status':'New dry-ideal-gas-v1 model, explicitly not a numerical port'},
      {'id':'А-05','file':'DatabaseModule.kt; RoomMigrations.kt','finding':'MIGRATION_1_2 is declared but not registered in the current builder; destructive fallback is enabled','status':'Legacy migration acceptance pending; portable storage is separate SQLite database'},
      {'id':'А-06','file':'Archived source snapshots','finding':'Archived DatabaseModule.kt differs from repository base; old static results must not be treated as evidence of the current runtime','status':'Historical 7 PASS / 3 FINDING retained as historical evidence only'}]
    report={'source_revision':base,'supplied_files':inventory,'legacy_files':code,'legacy_extensions':dict(stats),
      'unique_embedded_images':len(images),'duplicate_image_groups':[v for v in images.values() if len(v)>1], 'findings':findings}
    (OUT/'source_audit.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
    # Keep extracted bodies local; originals are not copied into the public repository.
    (WORK/'_analysis/all_sources.txt').write_text('\n'.join(combined),encoding='utf-8')
    print(json.dumps({'supplied_files':len(inventory),'legacy_files':len(code),'kotlin_files':stats['.kt'],'unique_embedded_images':len(images),'findings':len(findings)},ensure_ascii=False))


if __name__=='__main__':main()
