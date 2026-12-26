"""Makes the cases: python gen_cases.py [task letters]      (all five: about 290 MB, two or three minutes)

It writes cases/<letter>_<number>_<label>.in and .out next to this file. An empty .out: the right answer is not known, only the time
counts. The cases are drawn from fixed seeds, so every run writes the same files.

To check a program against the examples of the contest as well, copy them by hand from the problem page (README.md) to
cases/<letter>_00_published.in and .out (01, 02 ... for more): grade.py takes every pair it finds.
"""
import os
import random
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, "cases")


def fmt_a(trees):
    L = [str(len(trees))]
    for n, e in trees: L.append(str(n)); L += ["%d %d %d" % (a + 1, b + 1, w) for a, b, w in e]
    return "\n".join(L) + "\n"


def fmt_d(pairs):
    L = [str(len(pairs))]
    for p, q in pairs: L += [str(len(p)), " ".join(map(str, p)), " ".join(map(str, q))]
    return "\n".join(L) + "\n"


def fmt_e(boards):
    L = [str(len(boards))]
    for b in boards: L.append("%d %d" % (len(b), len(b[0]))); L += b
    return "\n".join(L) + "\n"


PARTS = {'A': ['small', 'b1', 'b2', 'b3'], 'B': ['s'], 'C': ['s', 'b', 'b2'], 'D': ['small', 'f0', 'f1', 'f2', 'f3', 'f4', 'f5', 'f6', 'f7', 'f8', 'f9'], 'E': ['small', 'pairs', 'mid', 'mid2', 'big']}


def make(X, part):
    """one part of the cases of one task; the seed names both"""
    t0=time.time(); g=random.Random("strict"+X+part)
    def put(n,label,i,o):
        for e,t in ((".in",i),(".out",o)):
            with open(os.path.join(OUT,"%s_%02d_%s%s"%(X,n,label,e)),"w",newline="\n") as f: f.write(t)
        print(X,n,label,"%d bytes, %.0f s"%(len(i),time.time()-t0),flush=True)
    if X=="A":
        import solve_a as R
        big=10**12
        def tree(n,shape,w):
            e=[]
            for i in range(1,n):
                p={"random":lambda:g.randint(0,i-1),"path":lambda:i-1,"star":lambda:0,"near":lambda:g.randint(max(0,i-3),i-1),"cat":lambda:i-1 if i<n//2 else g.randint(0,n//2-1)}[shape]()
                e.append((p,i,w(i)))
            q=list(range(n)); g.shuffle(q); e=[(q[a],q[b],c) if g.random()<.5 else (q[b],q[a],c) for a,b,c in e]; g.shuffle(e); return n,e
        def case(k,label,T): put(k,label,fmt_a(T),"\n".join(str(R.total_fast(n,e)%998244353) for n,e in T)+"\n")
        if part == "small":
            case(30,"many_small",[tree(g.randint(2,12),g.choice(("random","path","star","near","cat")),(lambda m:lambda i:g.randint(1,m))(g.choice((1,2,5,big)))) for _ in range(30000)])
            case(31,"many_medium",[tree(g.randint(50,1500),g.choice(("random","path","star","near","cat")),(lambda m:lambda i:g.randint(1,m))(g.choice((1,3,100,big)))) for _ in range(250)])
            case(32,"pairs",[tree(2,"path",lambda i:g.randint(1,big)) for _ in range(125000)])
        N=250000
        if part == "b1": case(40,"full_random",[tree(N,"random",lambda i:g.randint(1,big))]); case(41,"full_path",[tree(N,"path",lambda i:g.randint(1,big))])
        if part == "b2": case(42,"full_path_rising",[tree(N,"path",lambda i:i*3000000)]); case(43,"full_star",[tree(N,"star",lambda i:g.randint(1,big))])
        if part == "b3": case(44,"full_near_ties",[tree(N,"near",lambda i:g.randint(1,4))]); case(45,"full_caterpillar",[tree(N,"cat",lambda i:g.randint(1,big))])
    if X=="D":
        import solve_d as R
        def pair(n,kind):
            p=list(range(1,n+1)); g.shuffle(p); q=p[:]
            if kind=="random": g.shuffle(q)
            elif kind=="nudge":
                for _ in range(g.randint(1,3*n)):
                    i=g.randrange(n-1)
                    if q[i]<q[i+1]: q[i],q[i+1]=q[i+1],q[i]
            elif kind=="local":                                    # Q: P shuffled inside short blocks
                b=g.choice((3,8,50))
                for i in range(0,n,b): x=q[i:i+b]; g.shuffle(x); q[i:i+b]=x
            elif kind=="reach":                                    # a reachable result, then one place raised a little
                g.shuffle(q); a,b=(p,q) if p<=q else (q,p); p=a; q=R.fast(a,b); i=g.randrange(n//4,n-1); q[i],q[i+1]=q[i+1],q[i]
            elif kind=="step":                                     # the first value one step larger, the rest in the order of P
                v=p[0]
                if v<n: q=[v+1]+[x for x in p if x!=v+1]
            elif kind=="sorted": p.sort(); g.shuffle(q)
            elif kind=="dec":                                      # small values start late: few ways to close a candidate
                w=g.choice((2,5,30,n/20+2,n/4+2)); f=lambda: [v for _,v in sorted((-v+g.random()*w,v) for v in range(1,n+1))]; p,q=f(),f()
            elif kind=="deep":                                     # Q can be followed for about half of its length, then not
                m=n//2; a,w,v=m+g.randint(1,n//4),m-g.randint(1,n//4),0; v=g.randint(1,w-1); r=[x for x in range(1,n+1) if x not in (a,w,v,m)]; g.shuffle(r); p=[m,v,a]+r; p.insert(g.randint(4,n-1),w)
                c=n//2+g.randint(-n//8,n//8); rest=[x for x in r]; g.shuffle(rest); q=[a,w]+rest[:c]+[m]+rest[c:]+[v]
            return (p,q) if p<=q else (q,p)
        def case(k,label,I):
            A=[R.fast(p,q) for p,q in I]; put(k,label,fmt_d(I),"\n".join(" ".join(map(str,a)) for a in A)+"\n")
        K=("random","nudge","local","reach","step","sorted")
        if part == "small":
            case(30,"many_small",[pair(g.randint(4,14),g.choice(K)) for _ in range(20000)]); case(31,"many_medium",[pair(g.randint(100,3000),g.choice(K)) for _ in range(200)])
            case(33,"many_small_blocked",[pair(g.randint(6,14),g.choice(("dec","dec","deep"))) for _ in range(20000)]); case(34,"many_medium_blocked",[pair(g.randint(100,3000),g.choice(("dec","deep"))) for _ in range(200)])
            case(32,"pairs",[pair(2,"random") for _ in range(500000)])
        for j,k in enumerate(K+("deep","dec","dec","dec")):
            if part=="f"+str(j): case(40+j,"full_"+k,[pair(10**6,k)])
    if X=="E":
        import solve_e as R
        def board(n,m,full,empty=.2,near=.3):
            r=[]
            while len(r)<n:
                k=g.random()
                if k<full: r+=["O"*m]*g.randint(1,4)
                elif k<full+empty: r+=["."*m]*g.randint(1,3)
                elif k<full+empty+near and r:
                    x=list(r[-g.randint(1,min(3,len(r)))]); j=g.randrange(m)
                    if g.random()<.6: x[j]=".O"[x[j]=="."]
                    r.append("".join(x))
                else: r.append("".join(g.choice(".O") for _ in range(m)))
            return r[:n]
        def case(k,label,B,f): put(k,label,fmt_e(B),"\n".join(str(f(b)) for b in B)+"\n" if f else "")
        if part == "small": case(30,"many_small",[board(g.randint(2,14),g.randint(2,10),g.choice((0,.15,.35))) for _ in range(5000)],R.wide)
        if part == "pairs":
            m={}
            def f(b):
                k=tuple(b)
                if k not in m: m[k]=R.wide(b)
                return m[k]
            case(32,"two_rows",[board(2,g.choice((2,3)),.2) if g.random()<.9 else board(2,5,.3) for _ in range(250000)],f)
        if part == "mid": case(33,"rows_1500_full_rows",[board(1500,w,.12) for w in (3,5,9)],R.wide)
        if part == "mid2": case(34,"rows_3000_full_rows",[board(3000,7,.1)],R.wide)
        N=500000
        if part == "big":
            case(40,"full_width10",[board(N,10,.05)],R.simple); case(41,"full_width2",[board(N,2,.2)],R.simple)
            x=[r for r in board(int(N*1.3),9,0) if r!="O"*9][:N]; case(42,"full_width9_no_full_rows",[x],R.simple); case(43,"full_width9_full_rows_time_only",[board(N,9,.1)],None)
    if X=="C":
        import solve_c as R
        def case(k,label,A): put(k,label,"%d\n%s\n"%(len(A)," ".join(map(str,A))),"\n".join(map(str,R.solve(A)))+"\n")
        if part == "s":
            for k,n in enumerate((12,17,23,31,40)): case(30+k,"random",sorted(g.sample(range(R.M),n)))
        if part == "b": case(40,"full_small_values",list(range(80)))
        if part == "b2": case(41,"full_random",sorted(g.sample(range(R.M),80)))
    if X=="B":
        import solve_b as R
        for k,n in enumerate((6,7,8,8)):
            S=R.achievable_by_stack(n); A=[g.randint(1,n) for _ in range(n)]; put(30+k,"random","%d\n%s\n"%(n," ".join(map(str,A))),"%d\n"%R.count(A,S))
        for k,(n,v) in enumerate(((12,7),(30,30),(50,1),(50,37),(50,50))): put(40+k,"known_family","%d\n%s\n"%(n," ".join(["1"]*(n-1)+[str(v)])),"%d\n"%v)


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    for x in (sys.argv[1] if len(sys.argv) > 1 else "ABCDE").upper():
        for q in PARTS[x]: make(x, q)
