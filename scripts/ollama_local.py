"""Run the project-local Ollama runtime and models, on loopback and CPU only."""
import argparse
import os
from pathlib import Path
import subprocess

ROOT=Path(__file__).resolve().parents[1]

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('command',choices=['serve','pull','show','list','version'])
    a=p.parse_args()
    runtime=ROOT/'.cache/ollama-runtime/bin/ollama'
    if not runtime.is_file():
        p.error('Runtime absent : voir plan/contributions/hassan/demo-locale.md')
    env=os.environ.copy()
    env.update(OLLAMA_HOST='127.0.0.1:11434',OLLAMA_MODELS=str(ROOT/'.cache/ollama-models'),
               OLLAMA_NO_CLOUD='1',CUDA_VISIBLE_DEVICES='-1',ROCR_VISIBLE_DEVICES='-1',OLLAMA_VULKAN='0',
               OLLAMA_NUM_PARALLEL='1',OLLAMA_MAX_LOADED_MODELS='1')
    arguments={'serve':['serve'],'pull':['pull','qwen3:1.7b'],'show':['show','qwen3:1.7b'],
               'list':['list'],'version':['--version']}[a.command]
    return subprocess.call([str(runtime),*arguments],env=env)

if __name__=='__main__': raise SystemExit(main())
