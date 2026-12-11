#!/usr/bin/env python3
import hashlib, json, math, os, random, struct

MASK64 = (1 << 64) - 1
def _primes(n):
    ps, x = [], 2
    while len(ps) < n:
        if all(x % p != 0 for p in ps): ps.append(x)
        x += 1
    return ps
H0 = [math.isqrt(p << 128) & MASK64 for p in _primes(8)]
def _icbrt64(p):
    n, lo, hi = p << 192, 0, 1 << 72
    while lo < hi:
        m = (lo + hi + 1) >> 1
        if m*m*m <= n: lo = m
        else: hi = m - 1
    return lo & MASK64
K = [_icbrt64(p) for p in _primes(80)]

def sha512_compress(H, M):
    rotr = lambda x, n: ((x >> n) | (x << (64 - n))) & MASK64
    W = list(M) + [0]*64
    for t in range(16, 80):
        s0 = rotr(W[t-15],1)^rotr(W[t-15],8)^(W[t-15]>>7)
        s1 = rotr(W[t-2],19)^rotr(W[t-2],61)^(W[t-2]>>6)
        W[t] = (s1 + W[t-7] + s0 + W[t-16]) & MASK64
    a,b,c,d,e,f,g,h = H
    for t in range(80):
        S1 = rotr(e,14)^rotr(e,18)^rotr(e,41)
        ch = (e&f)^((~e&MASK64)&g)
        T1 = (h + S1 + ch + K[t] + W[t]) & MASK64
        S0 = rotr(a,28)^rotr(a,34)^rotr(a,39)
        maj = (a&b)^(a&c)^(b&c)
        T2 = (S0 + maj) & MASK64
        h,g,f,e,d,c,b,a = g,f,e,(d+T1)&MASK64,c,b,a,(T1+T2)&MASK64
    return [(x+y)&MASK64 for x,y in zip(H,[a,b,c,d,e,f,g,h])]

def pad512(msg):
    assert len(msg) <= 111
    p = msg + b"\x80" + b"\x00"*(111-len(msg)) + struct.pack(">QQ", 0, len(msg)*8)
    return list(struct.unpack(">16Q", p))

def parse_slp(path, fiv):
    wid = {f"x{i+1}": i for i in range(1024)} if fiv else {**{f"iv{i+1}": i for i in range(512)}, **{f"x{i+1}": 512+i for i in range(1024)}}
    nin = 1024 if fiv else 1536
    gates, cnt = [], {"AND":0,"XOR":0,"XNOR":0}
    gd, ad = [0]*nin, [0]*nin
    inslp = False
    with open(path) as f:
        for raw in f:
            s = raw.strip()
            if not s or s.startswith("#"): continue
            if s == "begin SLP": inslp = True; continue
            if s == "end SLP": inslp = False; continue
            if not inslp: continue
            op, dst, a, b = s.split()
            assert op in cnt and dst not in wid
            ia, ib = wid[a], wid[b]
            wid[dst] = nin + len(gates)
            gates.append((op, ia, ib)); cnt[op] += 1
            gd.append(max(gd[ia], gd[ib]) + 1)
            ad.append(max(ad[ia], ad[ib]) + (1 if op == "AND" else 0))
    oids = [wid[f"y{i+1}"] for i in range(512)]
    live = set(oids)
    for i in range(len(gates)-1, -1, -1):
        if (nin+i) in live: live.add(gates[i][1]); live.add(gates[i][2])
    assert sum(1 for i in range(len(gates)) if (nin+i) not in live) == 0
    return nin, gates, oids, cnt, max(gd[o] for o in oids), max(ad[o] for o in oids)

def ev(nin, gates, oids, fiv, Hs, Ms):
    n = len(Hs); mask = (1 << n) - 1; vals = [0]*(nin + len(gates))
    if fiv:
        for w in range(16):
            for b in range(64):
                v = 0
                for k in range(n):
                    if (Ms[k][w]>>b)&1: v |= (1<<k)
                vals[w*64+b] = v
    else:
        for w in range(8):
            for b in range(64):
                v = 0
                for k in range(n):
                    if (Hs[k][w]>>b)&1: v |= (1<<k)
                vals[w*64+b] = v
        for w in range(16):
            for b in range(64):
                v = 0
                for k in range(n):
                    if (Ms[k][w]>>b)&1: v |= (1<<k)
                vals[512+w*64+b] = v
    for i, (op, a, b) in enumerate(gates):
        if op == "AND": vals[nin+i] = vals[a] & vals[b]
        elif op == "XOR": vals[nin+i] = vals[a] ^ vals[b]
        else: vals[nin+i] = (vals[a] ^ vals[b]) ^ mask
    return [[sum((((vals[oids[w*64+b]]>>k)&1)<<b) for b in range(64)) for w in range(8)] for k in range(n)]

def main():
    root = os.path.dirname(os.path.abspath(__file__))
    idx = json.load(open(os.path.join(root, "circuits", "index.json")))
    rng = random.Random(0x5A512C17)
    msgs = [b"", b"abc", b"abcdefghbcdefghicdefghijdefghijkefghijklfghijklmghijklmnhijklmno"]
    for row in idx["circuits"]:
        fiv = row["fixed_iv"]
        nin, gates, oids, cnt, gd, ad = parse_slp(os.path.join(root, row["file"]), fiv)
        tot = sum(cnt.values())
        assert (nin, tot, cnt["AND"], cnt["XOR"], cnt["XNOR"], gd, ad) == (row["inputs"], row["total_gates"], row["and_gates"], row["xor_gates"], row["xnor_gates"], row["gate_depth"], row["and_depth"])
        Hs, Ms = [], []
        for k in range(64):
            H = list(H0) if (fiv or k < 3) else ([0]*8 if k == 3 else ([MASK64]*8 if k == 4 else [rng.getrandbits(64) for _ in range(8)]))
            M = pad512(msgs[k]) if k < 3 else ([0]*16 if k == 3 else ([MASK64]*16 if k == 4 else [rng.getrandbits(64) for _ in range(16)]))
            Hs.append(H); Ms.append(M)
        got = ev(nin, gates, oids, fiv, Hs, Ms)
        for k in range(64):
            ref = sha512_compress(Hs[k], Ms[k])
            if k < 3: assert "".join(f"{w:016x}" for w in ref) == hashlib.sha512(msgs[k]).hexdigest()
            assert got[k] == ref
        mut = list(gates); mid = len(mut) - 1; op, ia, ib = mut[mid]
        mut[mid] = ("XNOR" if op == "XOR" else "XOR", ia, ib)
        assert ev(nin, mut, oids, fiv, Hs[:4], Ms[:4]) != [sha512_compress(Hs[k], Ms[k]) for k in range(4)]
        print(f"[PASS] {row['name']:34s}: {tot:7d}g ({cnt['AND']:6d}A, 0 NOT) | GD={gd:5d} | AD={ad:4d} | 64/64 + hashlib + mutation OK")
    print(f"ALL {len(idx['circuits'])} SHA-512 CIRCUITS VERIFIED.")
if __name__ == "__main__": main()
