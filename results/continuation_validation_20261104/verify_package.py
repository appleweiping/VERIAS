"""Verify delivery hashes and every regular-file archive member; execute nothing."""
from pathlib import Path
import hashlib
import json
import tarfile


def sha(data):return hashlib.sha256(data).hexdigest()


def main():
    root=Path(__file__).resolve().parent
    manifest=json.loads((root/'SHA256SUMS.json').read_text())
    for row in manifest['files']:
        relative=Path(row['path'])
        if relative.is_absolute() or '..' in relative.parts:raise ValueError('Unsafe delivery path')
        path=root/relative
        if path.is_symlink() or not path.is_file():raise ValueError('Missing/nonregular delivery file: '+str(relative))
        data=path.read_bytes()
        if len(data)!=row['bytes'] or sha(data)!=row['sha256']:raise ValueError('Delivery hash mismatch: '+str(relative))
    rows=json.loads((root/'MEMBERS.json').read_text())['files']
    for row in rows:
        if row['group']=='loose':
            data=(root/row['member']).read_bytes()
            if len(data)!=row['bytes'] or sha(data)!=row['sha256']:raise ValueError('Loose capture bytes differ')
    archives=json.loads((root/'ARCHIVES.json').read_text())['archives'];count=0
    for archive in archives:
        expected={r['member']:r for r in rows if r['group']==archive['path']}
        if archive['bytes']>=100_000_000:raise ValueError('Archive exceeds the 100 MB cap')
        with tarfile.open(root/archive['path'],'r:gz') as tar:
            members=tar.getmembers()
            if len(members)!=len(expected):raise ValueError('Archive inventory mismatch')
            for member in members:
                if (not member.isfile() or member.name.startswith('/') or '..' in Path(member.name).parts
                        or member.name not in expected):raise ValueError('Unsafe/unknown archive member')
                row=expected[member.name];data=tar.extractfile(member).read()
                if len(data)!=row['bytes'] or sha(data)!=row['sha256']:raise ValueError('Archive member hash mismatch')
                count+=1
    print(json.dumps({'delivery_files_checked':len(manifest['files']),'archives_checked':len(archives),
                      'archive_members_checked':count,'symlinks_allowed':False,'result':'passed'},indent=2))


if __name__=='__main__':main()
