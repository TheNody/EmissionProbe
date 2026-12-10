"""Package the committed repository and extract a clean defence-materials folder."""
import hashlib
import subprocess
from pathlib import Path, PurePosixPath
from zipfile import ZipFile

ROOT=Path(__file__).resolve().parents[1]
DEST=ROOT.parent/'Итоговый комплект'
ARCHIVE=ROOT.parent/'EmissionProbe_10-12-2026.zip'
revision=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip()
subprocess.run(['git','archive','--format=zip','--prefix=EmissionProbe/','--output='+str(ARCHIVE),'HEAD'],cwd=ROOT,check=True)
DEST.mkdir(exist_ok=True)
with ZipFile(ARCHIVE) as z:
    assert z.testzip() is None
    prefix='EmissionProbe/deliverables/'
    for info in z.infolist():
        if not info.filename.startswith(prefix) or info.is_dir():continue
        rel=PurePosixPath(info.filename[len(prefix):]);target=DEST.joinpath(*rel.parts)
        assert target.resolve().is_relative_to(DEST.resolve())
        target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(z.read(info))
(DEST/'ВЕРСИЯ.txt').write_text('EmissionProbe · 10.12.2026\nGit: '+revision+'\nМатериалы соответствуют опубликованному состоянию репозитория.\n',encoding='utf-8')
checks=[]
for path in sorted(DEST.rglob('*')):
    if path.is_file() and path.name!='SHA256SUMS.txt':
        checks.append(hashlib.sha256(path.read_bytes()).hexdigest()+'  '+path.relative_to(DEST).as_posix())
(DEST/'SHA256SUMS.txt').write_text('\n'.join(checks)+'\n',encoding='utf-8')
print('Defence folder:',DEST)
print('Complete source archive:',ARCHIVE)
print('Archive bytes:',ARCHIVE.stat().st_size)
