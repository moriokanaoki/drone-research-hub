from pathlib import Path
import hashlib
import json
import shutil
from zipfile import ZipFile, ZIP_DEFLATED

work = Path(__file__).resolve().parent
stage = work/'depth_release'
out = work.parent/'outputs'
evidence = stage/'evidence'/'vertical'
trial = json.loads((evidence/'depth_results.json').read_text())
assert len(trial)==10 and all(v['n']>0 for v in trial.values())
assert abs(trial['WATER depth']['first']+3.96)<.001
assert trial['blocked pressure read']['first'] is None
mp = json.loads((evidence/'mission_planner_check.json').read_text(encoding='utf-8-sig'))
assert mp['field']=='MAV_AW_VERT_M' and sum(mp['frames'].values())==35
assert len(json.loads((evidence/'metrics.json').read_text())['cases'])==9
files=sorted(p for p in stage.rglob('*') if p.is_file() and '__pycache__' not in p.parts)
archive=out/'BlueROV深度センサ_単一GPS統合版.zip'
with ZipFile(archive,'w',ZIP_DEFLATED) as z:
    hashes={}
    for p in files:
        n=p.relative_to(stage).as_posix()
        z.write(p,n)
        hashes[n]=hashlib.sha256(p.read_bytes()).hexdigest()
    z.writestr('SHA256SUMS.txt',''.join(f'{v}  {k}\n' for k,v in hashes.items()))
with ZipFile(archive) as z:
    assert z.testzip() is None
    assert all(hashlib.sha256(z.read(n)).hexdigest()==v for n,v in hashes.items())
    assert not any(n.startswith('runtime/') and 'ms5837.py' in n for n in z.namelist())
shutil.copyfile(stage/'導入手順.txt',out/'BlueROV深度センサ_配線と表示手順.txt')
print(len(files),archive.stat().st_size,mp)
