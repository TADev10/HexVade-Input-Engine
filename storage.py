import json, pathlib, tempfile, os

def read_json(path, default):
    try:
        value=json.loads(pathlib.Path(path).read_text(encoding='utf-8'))
        return value if isinstance(value,type(default)) else default
    except (OSError,ValueError): return default

def atomic_json(path, value):
    path=pathlib.Path(path); path.parent.mkdir(parents=True,exist_ok=True)
    fd,tmp=tempfile.mkstemp(dir=path.parent,prefix=path.name+'.')
    try:
        with os.fdopen(fd,'w',encoding='utf-8') as f: json.dump(value,f,ensure_ascii=False,indent=2)
        os.replace(tmp,path)
    finally:
        if os.path.exists(tmp): os.unlink(tmp)
