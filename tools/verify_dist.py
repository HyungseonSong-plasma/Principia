"""Offline structural verification of release wheel and source distribution."""
import argparse,base64,csv,hashlib,io,json,tarfile,zipfile
from email.parser import BytesParser
from pathlib import Path,PurePosixPath

def require(ok,message):
    if not ok: raise ValueError(message)

def safe(name):
    p=PurePosixPath(name)
    return bool(name) and not p.is_absolute() and ".." not in p.parts and "\\" not in name

def check_metadata(raw,version):
    m=BytesParser().parsebytes(raw)
    require(m["Name"]=="principia-core","unexpected project")
    require(m["Version"]==version,"unexpected version")
    require(m["License-Expression"]=="MIT","MIT metadata missing")
    require(m["Requires-Python"]==">=3.10","unexpected Python requirement")
    require(not m.get_all("Requires-Dist"),"unexpected runtime dependencies")
    require(m.get_content_type()=="text/plain" or m["Description-Content-Type"]=="text/markdown","invalid description metadata")
    return {"name":m["Name"],"version":m["Version"],"license":m["License-Expression"],"requires_python":m["Requires-Python"]}

def verify(wheel,sdist,version):
    with zipfile.ZipFile(wheel) as z:
        files=z.namelist()
        require(len(files)==len(set(files)) and all(safe(n) for n in files),"unsafe/duplicate wheel member")
        require(z.testzip() is None,"corrupt wheel")
        meta=[n for n in files if n.endswith(".dist-info/METADATA")]
        require(len(meta)==1,"wheel METADATA roster")
        base=meta[0].rsplit("/",1)[0]
        metadata=check_metadata(z.read(meta[0]),version)
        require(all(n.startswith("principia/") or n.startswith(base+"/") for n in files),"unexpected wheel file")
        require("principia/cli.py" in files and "principia/__main__.py" in files,"CLI missing")
        require(base+"/licenses/LICENSE" in files,"wheel MIT license missing")
        require("principia = principia.cli:main" in z.read(base+"/entry_points.txt").decode(),"CLI entry point missing")
        require("Tag: py3-none-any" in z.read(base+"/WHEEL").decode(),"not universal wheel")
        record=base+"/RECORD"
        rows=list(csv.reader(io.StringIO(z.read(record).decode())))
        require(len(rows)==len(files) and {r[0] for r in rows}==set(files),"RECORD roster mismatch")
        for name,pin,size in rows:
            if name==record:
                require(not pin and not size,"RECORD must not hash itself")
                continue
            data=z.read(name)
            actual="sha256="+base64.urlsafe_b64encode(hashlib.sha256(data).digest()).rstrip(b"=").decode()
            require(pin==actual and int(size)==len(data),"wheel member digest mismatch")
    with tarfile.open(sdist,"r:gz") as t:
        members=t.getmembers()
        require(len({m.name for m in members})==len(members),"duplicate source members")
        require(all(safe(m.name) and (m.isfile() or m.isdir()) for m in members),"unsafe source member")
        roots={m.name.split("/")[0] for m in members}
        require(len(roots)==1,"invalid source distribution root")
        root=next(iter(roots))
        names={m.name[len(root)+1:] for m in members if m.isfile()}
        require({"LICENSE","README.md","pyproject.toml","PKG-INFO","principia/cli.py","tests/test_cli.py",
                 "benchmarks/fixtures/labels.json","benchmarks/results/comparison.json","tools/verify_dist.py"}<=names,"incomplete source distribution")
        allow=("principia/","tests/","examples/","docs/","benchmarks/","tools/","principia_core.egg-info/")
        exact={"LICENSE","README.md","pyproject.toml","PKG-INFO","MANIFEST.in","CHANGELOG.md","setup.cfg"}
        require(all(n in exact or n.startswith(allow) for n in names),"unexpected source file")
        require(not any("__pycache__" in n or n.endswith((".pyc",".pyo",".html",".zip")) for n in names),"unexpected generated/private artifact")
        check_metadata(t.extractfile(root+"/PKG-INFO").read(),version)
        require(t.extractfile(root+"/LICENSE").read()==zipfile.ZipFile(wheel).read(base+"/licenses/LICENSE"),"license differs")
    def pin(p):return {"filename":p.name,"bytes":p.stat().st_size,"sha256":hashlib.sha256(p.read_bytes()).hexdigest()}
    return {"status":"PASS","metadata":metadata,"wheel":pin(wheel),"sdist":pin(sdist),
            "wheel_files":len(files),"sdist_files":len(names),"runtime_dependencies":0,
            "scope":"offline structural check, not a PyPI upload or external package-index validation"}

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("wheel",type=Path);p.add_argument("sdist",type=Path);p.add_argument("--version",required=True)
    a=p.parse_args();print(json.dumps(verify(a.wheel,a.sdist,a.version),indent=2))
