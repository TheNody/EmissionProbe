"""Check container security settings and persistence across force-recreate."""
import json
import subprocess
import urllib.request
from datetime import datetime
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
BASE='http://127.0.0.1:8080'


def cmd(*args):
    result=subprocess.run(['wsl','--cd',str(ROOT),'-e',*args],capture_output=True,encoding='utf-8',check=True)
    return result.stdout.strip()


def request(path,data=None,method=None):
    req=urllib.request.Request(BASE+path,data=json.dumps(data).encode() if data is not None else None,
        headers={'Content-Type':'application/json'},method=method)
    with urllib.request.urlopen(req,timeout=10) as r:return json.load(r)


demo=json.loads((ROOT/'mvp/demo.json').read_text(encoding='utf-8'))
before=request('/api/calculations',{**demo,'title':'Container persistence check'})
cmd('docker','compose','up','-d','--force-recreate','--wait')
after=request('/api/calculations/'+before['id'])
assert before==after
identity=cmd('docker','compose','ps','-q')
info=json.loads(cmd('docker','inspect',identity))[0]
uid=cmd('docker','exec',identity,'id','-u')
assert uid=='10001'
assert info['State']['Health']['Status']=='healthy'
assert info['HostConfig']['ReadonlyRootfs']
assert all(p['HostIp']=='127.0.0.1' for ports in info['NetworkSettings']['Ports'].values() if ports for p in ports)
request('/api/calculations/'+before['id'],method='DELETE')
evidence={'executed_at':datetime.now().astimezone().isoformat(),'docker_version':cmd('docker','version','--format','{{.Server.Version}}'),
    'compose_version':cmd('docker','compose','version','--short'),'image_id':info['Image'],'health':'healthy','uid':uid,
    'read_only_rootfs':True,'loopback_only':True,'persistence_after_force_recreate':'PASS',
    'record_id':before['id'],'record_equal_before_after':before==after,'health_endpoint':request('/health')}
(ROOT/'deliverables/evidence/docker.json').write_text(json.dumps(evidence,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps(evidence,ensure_ascii=False,indent=2))
