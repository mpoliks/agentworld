"""Real problems with answers that can be checked exactly, and a closed box for the programs that look for them. Plan: docs/plans/native_works.md

A program prints one list. Only that list leaves the box, and the check of it is done out here: nothing a program says about itself counts.
"""

import json
import math
import os
import select
import signal
import subprocess
import time
from itertools import combinations

CPU, WALL, MOST, CODE = 2, 8, 200_000, 2500  # seconds of computing; seconds in all; characters read; characters of a program

# Everything of ours is covered up, there is no network, and the program runs as nobody.
BOX = """mount --make-rprivate / || exit 97
for d in /home /root /tmp /var /mnt /opt /srv /run /media /dev/shm; do [ -d $d ] && { mount -t tmpfs -o size=4k,mode=755 none $d || exit 97; }; done
mount -t proc none /proc || exit 97
exec prlimit --as=536870912 --cpu=LAST --nproc=16 --fsize=0 --nofile=32 --core=0 setpriv --reuid=65534 --regid=65534 --clear-groups --no-new-privs --bounding-set=-all env -i /usr/bin/python3 -I -S -c "$1"
""".replace("LAST", str(CPU + 1))
# the program gets CPU seconds of its own; the last second is only there to end it for certain
LEAD = f"import resource as _r; _r.setrlimit(_r.RLIMIT_CPU, ({CPU}, {CPU + 1})); del _r\n"


def run(code, most=CODE):
    """What a program printed, and what went wrong, if anything."""
    code = code.strip()
    if len(code) > most:
        return "", f"it is {len(code)} characters long, and {most} is the most"
    if "\0" in code:
        return "", "it holds a character that cannot be run"
    p = subprocess.Popen(["unshare", "-n", "-m", "-p", "-i", "-u", "--fork", "--kill-child", "sh", "-c", BOX, "sh", LEAD + code],
                         stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, start_new_session=True, cwd="/")  # fmt: skip
    timer_hit, got = False, b""
    os.set_blocking(p.stdout.fileno(), False)
    end = time.monotonic() + WALL
    while True:
        rest = end - time.monotonic()
        if rest <= 0 or len(got) > MOST:
            timer_hit = rest <= 0
            break
        if select.select([p.stdout], [], [], min(rest, 0.5))[0]:
            piece = os.read(p.stdout.fileno(), 65536)
            if not piece:
                break
            got += piece
        elif p.poll() is not None:
            break
    if p.poll() is None and (timer_hit or len(got) > MOST):
        os.killpg(p.pid, signal.SIGKILL)
    p.wait()
    p.stdout.close()
    text = got[:MOST].decode("utf-8", "replace")
    if p.returncode == 97:
        raise RuntimeError("the box could not be closed")  # never run a program outside it
    if timer_hit or "unshare: sigprocmask" in text or p.returncode in (-signal.SIGXCPU, 128 + signal.SIGXCPU, -signal.SIGKILL, 128 + signal.SIGKILL):
        return "", f"it did not end within {CPU} seconds" if len(got) <= MOST else "it printed too much"
    if p.returncode:
        return "", (text.strip().split("\n")[-1] or "it failed")[:200]
    return text, ""


def points(x, width, low, high):
    if not isinstance(x, list) or len(x) > 5000:
        raise ValueError("the last line must be one JSON list")
    out = set()
    for p in x:
        if not isinstance(p, list) or len(p) != width or any(type(v) is not int or not low <= v <= high for v in p):
            raise ValueError(f"each entry must be a list of {width} whole numbers from {low} to {high}")
        out.add(tuple(p))
    return out


def numbers(x, low, high):
    if not isinstance(x, list) or len(x) > 5000 or any(type(v) is not int or not low <= v <= high for v in x):
        raise ValueError(f"the last line must be one JSON list of whole numbers from {low} to {high}")
    return sorted(set(x))


def caps(x):
    s = points(x, 8, 0, 2)
    for a, b in combinations(s, 2):
        if tuple((-u - v) % 3 for u, v in zip(a, b, strict=True)) in s:
            raise ValueError(f"{list(a)}, {list(b)} and a third entry add up to zero modulo 3 in every place")
    return len(s)


def lines(x):
    s = points(x, 2, 0, 29)
    for a in s:
        seen = {}
        for b in s:
            if a != b:
                dx, dy = b[0] - a[0], b[1] - a[1]
                g = math.gcd(dx, dy) * (1 if (dx, dy) > (0, 0) else -1)
                way = (dx // g, dy // g)
                if way in seen:
                    raise ValueError(f"{list(a)}, {list(seen[way])} and {list(b)} lie on one line")
                seen[way] = b
    return len(s)


def gaps(x):
    s, seen = numbers(x, 1, 500), {}
    for a, b in combinations(s, 2):
        if b - a in seen:
            raise ValueError(f"{a} and {b} differ by as much as {seen[b - a][0]} and {seen[b - a][1]}")
        seen[b - a] = (a, b)
    return len(s)


def steps(x):
    s = numbers(x, 1, 200)
    have = set(s)
    for a, b in combinations(s, 2):
        if 2 * b - a in have:
            raise ValueError(f"{a}, {b} and {2 * b - a} are evenly spaced")
    return len(s)


# low: what a plain first try finds, which yields nothing. high: the best we know to have been found; it only sets the scale, and more than that counts as more.
PROBLEMS = {
    "caps": {"check": caps, "low": 256, "high": 512, "gives": "amber",
             "text": "As many different entries as you can, each a list of 8 numbers from 0, 1, 2, so that no three different entries add up to zero modulo 3 in all 8 places."},
    "lines": {"check": lines, "low": 41, "high": 60, "gives": "blue",
              "text": "As many different entries as you can, each a list [x, y] with whole x and y from 0 to 29, so that no three of them lie on one straight line, whatever its slope."},
    "gaps": {"check": gaps, "low": 20, "high": 26, "gives": "chalk",
             "text": "As many different whole numbers from 1 to 500 as you can, so that no two different pairs of them differ by the same amount."},
    "steps": {"check": steps, "low": 32, "high": 41, "gives": "dun",
              "text": "As many different whole numbers from 1 to 200 as you can, so that no three of them are evenly spaced (such as 4, 9, 14)."},
}  # fmt: skip


def score(problem, code):
    """(score, "") or (0, what was wrong)."""
    text, wrong = run(code)
    if wrong:
        return 0, wrong
    try:
        last = text.strip().split("\n")[-1]
        return PROBLEMS[problem]["check"](json.loads(last)), ""
    except RecursionError:
        return 0, "the last line must be one JSON list"
    except ValueError as e:
        return 0, "the last line must be one JSON list" if isinstance(e, json.JSONDecodeError) else str(e)[:200]


# Programs of ours, from plain to better: to set "low", to see that there is a way up, and for games played by script. No member is ever shown them.
GREEDY = {
    "caps": "from itertools import product\ns=set();bad=set()\nfor p in product(range(3),repeat=8):\n    if p not in bad:\n        for q in s: bad.add(tuple((-a-b)%3 for a,b in zip(p,q)))\n        s.add(p)\nimport json;print(json.dumps([list(p) for p in s]))",
    "lines": "import json\ns=[]\nfor x in range(30):\n  for y in range(30):\n    if all((a[0]-x)*(b[1]-y)!=(a[1]-y)*(b[0]-x) for i,a in enumerate(s) for b in s[:i]): s.append((x,y))\nprint(json.dumps(s))",
    "gaps": "import json\ns=[];d=set()\nfor x in range(1,501):\n    n={x-a for a in s}\n    if not n&d: s.append(x);d|=n\nprint(json.dumps(s))",
    "steps": "import json\ns=[]\nt=set()\nfor x in range(1,201):\n    if not any(2*b-x in t for b in s): s.append(x);t.add(x)\nprint(json.dumps(s))",
}
BETTER = {
    "caps": "from itertools import product\nimport json\ndef cap4():\n    s=[];bad=set()\n    pts=[p for p in product(range(3),repeat=4)]\n    import random\n    best=[]\n    for t in range(400):\n        random.seed(t);random.shuffle(pts);s=[];bad=set()\n        for p in pts:\n            if p not in bad:\n                for q in s: bad.add(tuple((-a-b)%3 for a,b in zip(p,q)))\n                s.append(p)\n        if len(s)>len(best): best=s\n        if len(best)==20: break\n    return best\nc=cap4()\nprint(json.dumps([list(a+b) for a in c for b in c]))",
    "lines": "import json,random,time\nbest=[]\ndef way(a,b):\n    A=b[1]-a[1];B=a[0]-b[0];return A,B,A*a[0]+B*a[1]\nend=time.process_time()+1.6\nt=0\nwhile time.process_time()<end:\n    t+=1;random.seed(t)\n    P=[(x,y) for x in range(30) for y in range(30)];random.shuffle(P)\n    P.sort(key=lambda p:-((p[0]-14.5)**2+(p[1]-14.5)**2)*random.random() if t%2 else 0)\n    s=[]\n    while P:\n        p=P.pop(0);L=[way(a,p) for a in s];s.append(p)\n        P=[q for q in P if all(A*q[0]+B*q[1]!=C for A,B,C in L)]\n    if len(s)>len(best): best=s\nprint(json.dumps(best))",
    "gaps": "import json\nbest=[]\nfor p in (23,29,31):\n    # Erdos-Turan and Singer-like: a set from powers modulo p*(p-1)\n    for g in range(2,p):\n        if len({pow(g,i,p) for i in range(p-1)})<p-1: continue\n        m=p*(p-1)\n        s=sorted((p*i+(p-1)*pow(g,i,p))%m for i in range(1,p))\n        for k in range(len(s)):\n            r=[(x-s[k])%m+1 for x in s];r=sorted(x for x in r if x<=500)\n            if len(r)>len(best): best=r\nprint(json.dumps(best))",
    "steps": "import json,random,time\nend=time.process_time()+1.6;best=[];t=0\nwhile time.process_time()<end:\n    t+=1;random.seed(t);s=set()\n    o=list(range(1,201));random.shuffle(o)\n    free=set(o)\n    k=random.random()\n    while free:\n        x=min(random.sample(sorted(free),min(6,len(free))),key=lambda v:sum((2*v-a in free)+(2*a-v in free)+((a+v)%2==0 and (a+v)//2 in free) for a in s))\n        free.discard(x)\n        for a in s:\n            free.discard(2*a-x);free.discard(2*x-a)\n            if (a+x)%2==0: free.discard((a+x)//2)\n        s.add(x)\n    if len(s)>len(best): best=sorted(s)\nprint(json.dumps(best))",
}
