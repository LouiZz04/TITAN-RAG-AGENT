"""Read-only runtime dependency and local-model diagnostic."""
import importlib.util
import json
import platform
from pathlib import Path
import shutil
import subprocess
import urllib.request

report={'python':platform.python_version(),'platform':platform.platform(),'dependencies':{}}
for name in ['networkx','numpy','sentence_transformers','torch']:
    report['dependencies'][name]=bool(importlib.util.find_spec(name))
import networkx
report['networkx_version']=networkx.__version__
report['bwrap']=shutil.which('bwrap')
if report['bwrap']:
    report['bwrap_version']=subprocess.check_output([report['bwrap'],'--version'],text=True).strip()
local=Path(__file__).resolve().parents[1]/'.cache/ollama-runtime/bin/ollama'
report['ollama_binary']=shutil.which('ollama') or (str(local) if local.is_file() else None)
try:
    http=urllib.request.build_opener(urllib.request.ProxyHandler({}))
    with http.open('http://127.0.0.1:11434/api/tags',timeout=3) as r:
        report['ollama_tags']=json.loads(r.read(262144))
    report['planned_model_present']=any(m['name']=='qwen3:1.7b' for m in report['ollama_tags'].get('models',[]))
except Exception as e:
    report['ollama_error']=str(e); report['planned_model_present']=False
print(json.dumps(report,ensure_ascii=False,indent=2))
