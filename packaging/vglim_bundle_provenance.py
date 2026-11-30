# SPDX-License-Identifier: Apache-2.0
"""Make local build metadata portable before signing the staged app."""
import base64
import csv
import hashlib
import io
import json
from pathlib import Path
import plistlib
import re
import sys


def rewrite(app: Path):
    contents = app.resolve(strict=True) / 'Contents'
    with (contents/'Info.plist').open('rb') as f:
        if plistlib.load(f)['CFBundleIdentifier'] != 'dev.studiorizi.omlx-vglim':
            raise ValueError('This is not an oMLX VGLIM staging bundle')
    resources = contents/'Resources'
    engine_commits = json.loads((resources/'omlx/_engine_commits.json').read_text())
    layer = resources/'Python/framework-mlx-base'
    site = layer/'lib/python3.11/site-packages'
    wheel_hashes = {}
    for file in site.glob('*.dist-info/direct_url.json'):
        data = json.loads(file.read_text())
        if not data.get('url','').startswith('file:'):
            continue
        key = re.split(r'-(?=\d)',file.parent.name,maxsplit=1)[0].replace('_','-')
        origin = engine_commits.get(key)
        if not origin or not origin['url'].startswith('https://github.com/') or not re.fullmatch(r'[0-9a-f]{40}', origin['commit']):
            raise ValueError(f'Local path without public provenance: {file.parent.name}')
        wheel_hashes[key] = data.get('archive_info',{}).get('hashes',{})
        payload = (json.dumps({'url':origin['url'],'vcs_info':{'vcs':'git','commit_id':origin['commit']}},sort_keys=True)+'\n').encode()
        record = file.parent/'RECORD'
        rows = list(csv.reader(io.StringIO(record.read_text())))
        relative = str(file.relative_to(site))
        matches = [row for row in rows if row[0]==relative]
        if len(matches)>1:
            raise ValueError(f'Duplicate RECORD entry: {relative}')
        digest = base64.urlsafe_b64encode(hashlib.sha256(payload).digest()).decode().rstrip('=')
        payload_record = [relative,'sha256='+digest,str(len(payload))]
        if matches:
            matches[0][:] = payload_record
        else:
            rows.append(payload_record)
        output=io.StringIO(newline='')
        csv.writer(output,lineterminator='\n').writerows(rows)
        file.write_bytes(payload)
        record.write_text(output.getvalue())
    cfg=layer/'pyvenv.cfg'
    config=cfg.read_text()
    for key,val in (('home','../cpython-3.11/bin'),('executable','../cpython-3.11/bin/python')):
        config,n=re.subn(rf'(?m)^{key}\s*=.*$',f'{key} = {val}',config)
        if n!=1:
            raise ValueError(f'Unexpected pyvenv.cfg {key} entries: {n}')
    cfg.write_text(config)
    (resources/'VGLIM-Build-Provenance.json').write_text(json.dumps({'engine_commits':engine_commits,'local_wheel_hashes':wheel_hashes},indent=2)+'\n')


if __name__=='__main__':
    if len(sys.argv)!=2:
        raise SystemExit('usage: vglim_bundle_provenance.py STAGED_APP')
    rewrite(Path(sys.argv[1]))
