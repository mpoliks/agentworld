#!/usr/bin/env bash
# Run only on an authorized disposable CUDA host. No provider API calls.
set -eu
work=$(mktemp -d)
cd "$work"

echo GPU_CHECK
nvidia-smi --query-gpu=name,driver_version,memory.total --format=csv
export LD_LIBRARY_PATH="/usr/local/cuda/lib64:$work/llama-b13304:${LD_LIBRARY_PATH:-}"
curl --retry 2 -fsSL --max-time 160 https://github.com/ggml-org/llama.cpp/releases/download/b13304/llama-b13304-bin-ubuntu-cuda-12.8-x64.tar.gz -o lib.tgz
echo "4608f69e25a100abf69f96a44d44cbf5adb0fc35ff8af2608d1a48ca75211772  lib.tgz" | sha256sum -c -
tar -xzf lib.tgz
cd llama-b13304
./llama-server --list-devices
echo DOWNLOADING
curl --retry 2 -fsSL --max-time 900 https://huggingface.co/unsloth/gemma-4-12b-it-GGUF/resolve/fc034cfff751157913579611efad8462ac1be606/gemma-4-12b-it-Q4_K_M.gguf -o model.gguf
echo "0a270ec9fe6b34f4a0d33992b6135117b484ebc4766ab76b51d4ae8c457e4c42  model.gguf" | sha256sum -c -
./llama-server --model model.gguf --host 127.0.0.1 --port 8899 --offline --no-ui --parallel 1 --ctx-size 4096 --jinja --reasoning off --threads 6 --fit on --fit-target 2048 --cache-ram 0 --device CUDA0 > "$work/server.log" 2>&1 &
server=$!
trap 'kill "$server" 2>/dev/null || true' EXIT
python -u - <<'PY'
import urllib.request as u,time,json,subprocess
url='http://127.0.0.1:8899'
for i in range(90):
 try:
  props=json.load(u.urlopen(url+'/props',timeout=3))
  break
 except Exception:time.sleep(1)
print('BUILD',props['build_info'],props['total_slots'],props['default_generation_settings']['n_ctx'])
for i in range(7):
 msg=('This is a neutral computer speed test. '*40)+' Return a JSON object with the field color set to blue.'
 body=dict(messages=[dict(role='user',content=msg)],max_tokens=128,temperature=.7,top_p=.95,top_k=40,seed=610000+i,cache_prompt=False,json_schema=dict(type='object',properties={'color':{'type':'string','enum':['blue','red']}},required=['color'],additionalProperties=False))
 t=time.monotonic()
 r=json.load(u.urlopen(u.Request(url+'/v1/chat/completions',json.dumps(body).encode(),{'Content-Type':'application/json'}),timeout=45))
 print('CHECK',i,round(time.monotonic()-t,4),r['usage'],r.get('timings'),r['choices'][0]['message']['content'])
subprocess.run(['nvidia-smi','--query-gpu=memory.used','--format=csv'])
PY
grep -i 'offloaded' "$work/server.log" || echo 'Layer count unavailable'
python -u - <<'PY'
import urllib.request as u,time,json
url='http://127.0.0.1:8899'
props=json.load(u.urlopen(url+'/props'))
print('template',bool(props.get('chat_template')))
for i in range(12):
 vals={k:(i+2)*j+.5 for j,k in enumerate('JKLM',1)}
 msg=f'Test {i}. '+('This is neutral placeholder text. '* (20+10*(i%4)))+'Copy these measurements exactly into a JSON object: '+str(vals)
 body=dict(messages=[dict(role='system',content='Return only the requested JSON.'),dict(role='user',content=msg)],max_tokens=128,temperature=.7,top_p=.95,top_k=40,seed=620000+i,cache_prompt=False,stream=False,chat_template_kwargs={'enable_thinking':False},json_schema=dict(type='object',properties={k:{'type':'number'} for k in vals},required=list(vals),additionalProperties=False))
 t=time.monotonic()
 r=json.load(u.urlopen(u.Request(url+'/v1/chat/completions',json.dumps(body).encode(),{'Content-Type':'application/json'}),timeout=10))
 out=r['choices'][0]['message']['content']
 try:ok=json.loads(out)==vals
 except ValueError:ok=False
 print(json.dumps([i,ok,round(time.monotonic()-t,4),r['usage']['prompt_tokens'],r['usage']['completion_tokens'],r.get('timings',{}).get('prompt_n')]))
PY
./llama-bench -m model.gguf -ngl 99 -p 512 -n 128 -r 4 -o md
echo FINISHED
