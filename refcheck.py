import json
# correct reference implementations
refs = {}
refs["t26_sudoku"] = """
def solve_sudoku(board):
    g=[row[:] for row in board]
    def ok(r,c,v):
        for i in range(9):
            if g[r][i]==v or g[i][c]==v: return False
        br,bc=3*(r//3),3*(c//3)
        for i in range(br,br+3):
            for j in range(bc,bc+3):
                if g[i][j]==v: return False
        return True
    def bt(pos):
        if pos==81: return True
        r,c=divmod(pos,9)
        if g[r][c]!=0: return bt(pos+1)
        for v in range(1,10):
            if ok(r,c,v):
                g[r][c]=v
                if bt(pos+1): return True
                g[r][c]=0
        return False
    bt(0)
    return g
"""
refs["t27_skyline"] = """
import heapq
def get_skyline(buildings):
    events=[]
    for L,R,H in buildings:
        events.append((L,-H,R)); events.append((R,0,0))
    events.sort()
    res=[]; heap=[(0,float('inf'))]
    for x,negH,R in events:
        while heap[0][1]<=x: heapq.heappop(heap)
        if negH<0: heapq.heappush(heap,(negH,R))
        cur=-heap[0][0]
        if not res or res[-1][1]!=cur: res.append([x,cur])
    return res
"""
refs["t28_text_justify"] = """
def full_justify(words,maxWidth):
    res=[]; line=[]; ln=0
    for w in words:
        if ln+len(line)+len(w)>maxWidth:
            for i in range(maxWidth-ln):
                line[i%(len(line)-1 or 1)]+=' '
            res.append(''.join(line)); line=[]; ln=0
        line.append(w); ln+=len(w)
    res.append(' '.join(line).ljust(maxWidth))
    return res
"""
refs["t29_max_flow"] = """
from collections import defaultdict,deque
def max_flow(n,edges,s,t):
    cap=defaultdict(int)
    g=defaultdict(set)
    for u,v,c in edges:
        cap[(u,v)]+=c; g[u].add(v); g[v].add(u)
    flow=0
    while True:
        par={s:None}; q=deque([s])
        while q:
            u=q.popleft()
            if u==t: break
            for v in g[u]:
                if v not in par and cap[(u,v)]>0:
                    par[v]=u; q.append(v)
        if t not in par: break
        b=float('inf'); v=t
        while v!=s: b=min(b,cap[(par[v],v)]); v=par[v]
        v=t
        while v!=s: cap[(par[v],v)]-=b; cap[(v,par[v])]+=b; v=par[v]
        flow+=b
    return flow
"""
refs["t30_word_break2"] = """
def word_break(s,words):
    W=set(words); from functools import lru_cache
    import sys; sys.setrecursionlimit(10000)
    memo={}
    def go(i):
        if i==len(s): return ['']
        if i in memo: return memo[i]
        out=[]
        for j in range(i+1,len(s)+1):
            if s[i:j] in W:
                for rest in go(j):
                    out.append(s[i:j]+('' if rest=='' else ' '+rest))
        memo[i]=out; return out
    return go(0)
"""

tests={t["id"]:t for t in json.load(open("tests5.json",encoding="utf-8"))["tests"]}
for tid,t in tests.items():
    code=refs[tid]+"\n"+t["asserts"]+"\nprint('PASS')"
    ns={}
    try:
        exec(code,ns); print(tid,"-> expected values OK")
    except Exception as e:
        print(tid,"-> MISMATCH:",repr(e))
