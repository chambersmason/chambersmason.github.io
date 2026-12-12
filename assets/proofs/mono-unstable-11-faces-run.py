"""Certified bounds for fewest-vertices-homogeneous-mono-unstable-polyhedron:  V_U <= 14  and  (fewest faces) F_U <= 11.

Two explicit convex polyhedra of uniform density, each with exactly one unstable equilibrium:
  A. VERTICES: 14 vertices with integer coordinates (24 triangular faces)            -> V_U <= 14;
  B. PLANES:   the body {x : A x + B y + C z <= D for the 11 integer rows (A, B, C, D)}, a polyhedron with 11 faces
     and 18 vertices (the vertices are computed exactly, as rational points, from the planes) -> fewest faces <= 11.
Everything is exact integer / rational arithmetic (fractions); no floats enter a decision (floats are used only to
print informative margins).

Checks performed on each body:
  1. convex hull by exhaustive search of supporting planes; every listed point is a vertex; the boundary is a closed
     surface with V - E + F = 2; the facets are the maximal coplanar vertex sets (so F is the true number of faces);
  2. centroid G of the solid by signed tetrahedra (done twice, from two different apex points; results must agree);
  3. for every vertex v: max over adjacent vertices w of <w - v, v - G>. v is unstable iff this is < 0 (the
     statement's definition). Exactly one vertex must be unstable, every other vertex must have a strictly positive
     maximum (no ties anywhere, else Degenerate is raised). The same test over all other vertices w must agree.
  Faces and edges are classified too and S - H + U = 2 is asserted as a consistency check.
For body B in addition: every vertex is the intersection of exactly three of the planes, every plane carries a facet,
and the edge graph found by the hull equals the graph "two vertices share two planes" (second, independent adjacency).
The lower end 7 of the printed interval is NOT computed here: it is the theorem of Bozoki, Domokos, Papp and Regos
(arXiv:2401.17906) quoted in the problem statement. Run time: a few seconds.
"""
import json
from fractions import Fraction
from math import gcd


class Degenerate(Exception):
    pass


def sub(a, b): return (a[0]-b[0], a[1]-b[1], a[2]-b[2])
def dot(a, b): return a[0]*b[0] + a[1]*b[1] + a[2]*b[2]
def cross(a, b): return (a[1]*b[2]-a[2]*b[1], a[2]*b[0]-a[0]*b[2], a[0]*b[1]-a[1]*b[0])


def to_int_points(pts):
    """Scale rational points by a common denominator: equilibria are scale invariant."""
    pts = [tuple(Fraction(c) for c in p) for p in pts]
    D = 1
    for p in pts:
        for c in p:
            D = D * c.denominator // gcd(D, c.denominator)
    return [tuple(int(c * D) for c in p) for p in pts], D


def hull(P):
    """P: integer points. Returns list of facets, each (vertex index cycle counter-clockwise seen from outside,
    integer outward normal). Raises if some point is not a vertex or the surface is not a closed sphere."""
    n = len(P)
    if len(set(P)) != n:
        raise Degenerate("repeated point")
    facets = {}
    for i in range(n):
        for j in range(i + 1, n):
            eij = sub(P[j], P[i])
            for k in range(j + 1, n):
                nr = cross(eij, sub(P[k], P[i]))
                if nr == (0, 0, 0):
                    raise Degenerate("three collinear points: %d %d %d" % (i, j, k))
                pos = neg = False
                on = []
                for l in range(n):
                    s = dot(nr, sub(P[l], P[i]))
                    if s > 0:
                        pos = True
                    elif s < 0:
                        neg = True
                    else:
                        on.append(l)
                    if pos and neg:
                        break
                if pos and neg:
                    continue
                if not (pos or neg):
                    raise Degenerate("all points coplanar")
                if pos:
                    nr = (-nr[0], -nr[1], -nr[2])
                key = frozenset(on)
                if key not in facets:
                    facets[key] = nr
    out = []
    for key, nr in facets.items():
        idx = sorted(key)
        # order as convex polygon, counter-clockwise about nr: start anywhere, repeatedly take the next corner
        cyc = [idx[0]]
        # find a true corner to start: point extreme in a generic in-plane direction
        d = cross(nr, (1, 0, 0))
        if d == (0, 0, 0):
            d = cross(nr, (0, 1, 0))
        e2 = cross(nr, d)
        start = max(idx, key=lambda t: (dot(P[t], d), dot(P[t], e2)))
        cyc = [start]
        while True:
            a = cyc[-1]
            b = None
            for c in idx:
                if c == a:
                    continue
                if b is None:
                    b = c
                    continue
                s = dot(nr, cross(sub(P[b], P[a]), sub(P[c], P[a])))
                if s < 0:
                    b = c
                elif s == 0:
                    raise Degenerate("collinear points in a facet")
            if b == start:
                break
            cyc.append(b)
            if len(cyc) > len(idx):
                raise Degenerate("facet ordering failed")
        if len(cyc) != len(idx):
            raise Degenerate("a point lies inside a facet: not a vertex")
        out.append((cyc, nr))
    used = set()
    edges = {}
    for fi, (cyc, nr) in enumerate(out):
        for t in range(len(cyc)):
            a, b = cyc[t], cyc[(t + 1) % len(cyc)]
            used.add(a)
            if (a, b) in edges:
                raise Degenerate("directed edge used twice")
            edges[(a, b)] = fi
    if len(used) != n:
        raise Degenerate("%d of the %d points are not vertices of the hull" % (n - len(used), n))
    for (a, b) in edges:
        if (b, a) not in edges:
            raise Degenerate("edge in only one facet")
    E = len(edges) // 2
    if n - E + len(out) != 2:
        raise Degenerate("Euler characteristic %d" % (n - E + len(out)))
    return out, edges


def centroid(P, facets):
    v6 = 0
    c = [0, 0, 0]
    for cyc, nr in facets:
        a = P[cyc[0]]
        for t in range(1, len(cyc) - 1):
            b, d = P[cyc[t]], P[cyc[t + 1]]
            w = dot(a, cross(b, d))
            v6 += w
            for q in range(3):
                c[q] += w * (a[q] + b[q] + d[q])
    if v6 <= 0:
        raise Degenerate("non-positive volume")
    return tuple(Fraction(c[q], 4 * v6) for q in range(3)), Fraction(v6, 6)


def classify(pts):
    """Returns dict with exact counts and float margins. Raises Degenerate on any tie."""
    P, D = to_int_points(pts)
    facets, edges = hull(P)
    G, vol = centroid(P, facets)
    n = len(P)
    r2 = max(dot(sub(p, G), sub(p, G)) for p in P)

    def ratio(s, den):  # sign(s) * sqrt(s^2 / den) as a float, safe for huge integers
        return (1 if s > 0 else -1) * float(Fraction(s * s) / den) ** 0.5
    stable, face_m = [], []
    for fi, (cyc, nr) in enumerate(facets):
        nn = dot(nr, nr)
        lam = Fraction(dot(sub(G, P[cyc[0]]), nr)) / nn
        if lam >= 0:
            raise Degenerate("centroid not strictly inside")
        q = tuple(G[t] - lam * nr[t] for t in range(3))
        m = None
        mf = None
        for t in range(len(cyc)):
            a, b = P[cyc[t]], P[cyc[(t + 1) % len(cyc)]]
            o = cross(sub(b, a), nr)
            s = dot(sub(q, a), o)
            sf = ratio(s, dot(o, o) * r2)
            if m is None or s > m:
                m = s
            if mf is None or sf > mf:
                mf = sf
        if m == 0:
            raise Degenerate("foot of G on the boundary of facet %d" % fi)
        if m < 0:
            stable.append(fi)
        face_m.append(mf)
    nbr = [set() for _ in range(n)]
    for (a, b) in edges:
        nbr[a].add(b)
    unstable, vert_m = [], []
    for v in range(n):
        d = sub(P[v], G)
        m = max(dot(d, sub(P[w], P[v])) for w in nbr[v])
        mall = max(dot(d, sub(P[w], P[v])) for w in range(n) if w != v)
        if m == 0 or mall == 0:
            raise Degenerate("vertex %d on the boundary of its normal cone" % v)
        if (m < 0) != (mall < 0):
            raise Degenerate("adjacent / global vertex tests disagree (cannot happen for a convex body)")
        if m < 0:
            unstable.append(v)
        vert_m.append(max(ratio(dot(d, sub(P[w], P[v])), dot(d, d) * dot(sub(P[w], P[v]), sub(P[w], P[v])))
                          for w in nbr[v]))
    saddles = []
    for (a, b), fa in edges.items():
        if a > b:
            continue
        fb = edges[(b, a)]
        e = sub(P[b], P[a])
        t = Fraction(dot(sub(G, P[a]), e)) / dot(e, e)
        if t == 0 or t == 1:
            raise Degenerate("foot of G on line of edge at an endpoint")
        if not (0 < t < 1):
            continue
        p = tuple(P[a][q] + t * e[q] for q in range(3))
        d = sub(p, G)
        na, nb = facets[fa][1], facets[fb][1]
        # d = al*na + be*nb, with d, na, nb all orthogonal to e
        aa, bb, ab = dot(na, na), dot(nb, nb), dot(na, nb)
        det = aa * bb - ab * ab
        al = (dot(d, na) * bb - dot(d, nb) * ab)
        be = (dot(d, nb) * aa - dot(d, na) * ab)
        if det <= 0:
            raise Degenerate("parallel facet normals at an edge")
        if al == 0 or be == 0:
            raise Degenerate("edge equilibrium on the boundary of the normal cone")
        if al > 0 and be > 0:
            saddles.append((a, b))
    S, H, U = len(stable), len(saddles), len(unstable)
    if S - H + U != 2:
        raise Degenerate("S - H + U = %d != 2 (internal inconsistency)" % (S - H + U))
    fm = sorted(face_m)
    vm = sorted(vert_m)
    return {"V": n, "E": len(edges) // 2, "F": len(facets), "S": S, "H": H, "U": U, "G": tuple(g / D for g in G), "volume": vol / D ** 3,
            "stable": stable, "unstable": unstable, "face_margins": fm, "vertex_margins": vm,
            "facet_sizes": sorted(len(c) for c, _ in facets)}


VERTICES = [
    (849, 10000, 3),
    (-4453, 6503, -29),
    (-6284, 3923, -24),
    (-7020, 1246, -4),
    (-6779, -1408, 29),
    (-5693, -3656, 69),
    (-4053, -5236, -142),
    (3089, -5853, -151),
    (5071, -4779, 124),
    (6649, -2907, -59),
    (7521, -315, -14),
    (7329, 2752, 20),
    (5798, 5828, 32),
    (-2023, -6097, 146),
]




PLANES = [
    (3, -84, -100000, -60),
    (-350, 401, 100000, 443),
    (-1000, 93, -29600, 646),
    (-1000, -243, 34200, 691),
    (-710, -1000, -23700, 578),
    (-13, -1000, 17700, 499),
    (743, -1000, -19600, 585),
    (1000, -294, 22500, 650),
    (1000, 38, -41100, 576),
    (1000, 705, 38200, 874),
    (184, 435, 100000, 383),
]


def det3(a, b, c):
    return a[0]*(b[1]*c[2]-b[2]*c[1]) - a[1]*(b[0]*c[2]-b[2]*c[0]) + a[2]*(b[0]*c[1]-b[1]*c[0])


def vertices_from_planes(planes):
    """All points where three planes meet and all inequalities hold: {exact point: set of tight planes}."""
    out = {}
    m = len(planes)
    for i in range(m):
        for j in range(i + 1, m):
            for k in range(j + 1, m):
                a, b, c = planes[i], planes[j], planes[k]
                d = det3(a, b, c)
                if d == 0:
                    continue
                r = (a[3], b[3], c[3])
                x = Fraction(det3((r[0], a[1], a[2]), (r[1], b[1], b[2]), (r[2], c[1], c[2])), d)
                y = Fraction(det3((a[0], r[0], a[2]), (b[0], r[1], b[2]), (c[0], r[2], c[2])), d)
                z = Fraction(det3((a[0], a[1], r[0]), (b[0], b[1], r[1]), (c[0], c[1], r[2])), d)
                if all(q[0]*x + q[1]*y + q[2]*z <= q[3] for q in planes):
                    out.setdefault((x, y, z), set()).update(
                        t for t, q in enumerate(planes) if q[0]*x + q[1]*y + q[2]*z == q[3])
    return out


def centroid_from(P, facets, apex):
    """Second centroid computation: tetrahedra with apex at an arbitrary rational point."""
    v6 = 0
    c = [0, 0, 0]
    for cyc, nr in facets:
        a = sub(P[cyc[0]], apex)
        for t in range(1, len(cyc) - 1):
            b, d = sub(P[cyc[t]], apex), sub(P[cyc[t + 1]], apex)
            w = dot(a, cross(b, d))
            v6 += w
            for q in range(3):
                c[q] += w * (a[q] + b[q] + d[q])
    return tuple(Fraction(c[q]) / (4 * v6) + apex[q] for q in range(3)), Fraction(v6) / 6


def certify(points, name):
    res = classify(points)
    P, D = to_int_points(points)
    facets, edges = hull(P)
    n = len(P)
    apex = tuple(Fraction(sum(p[q] for p in P), n) for q in range(3))
    G2, vol2 = centroid_from(P, facets, apex)
    assert tuple(g / D for g in G2) == res["G"] and vol2 / D ** 3 == res["volume"], "centroid cross-check failed"
    print("%s: V=%d E=%d F=%d  stable faces S=%d, saddles H=%d, unstable vertices U=%d"
          % (name, res["V"], res["E"], res["F"], res["S"], res["H"], res["U"]))
    print("  centroid G ~", ["%.6f" % float(g) for g in res["G"]], " facet sizes", res["facet_sizes"])
    print("  vertex margins max_w cos(w-v, v-G), sorted:", ["%.4f" % m for m in res["vertex_margins"]])
    if res["U"] != 1:
        raise Degenerate("not mono-unstable")
    return res, edges


def main():
    res_a, _ = certify(VERTICES, "A (vertices)")
    if not (res_a["V"] == len(VERTICES) == 14):
        raise Degenerate("body A does not have 14 vertices")
    vp = vertices_from_planes(PLANES)
    pts = list(vp)
    if any(len(vp[p]) != 3 for p in pts):
        raise Degenerate("body B: a vertex on more or fewer than three planes")
    if set().union(*vp.values()) != set(range(len(PLANES))):
        raise Degenerate("body B: a plane carries no vertex")
    res_b, edges = certify(pts, "B (planes)  ")
    if res_b["F"] != len(PLANES) or res_b["V"] != len(pts):
        raise Degenerate("body B: face count differs from the number of planes")
    adj_planes = {(i, j) for i in range(len(pts)) for j in range(len(pts)) if i != j and len(vp[pts[i]] & vp[pts[j]]) == 2}
    if adj_planes != set(edges):
        raise Degenerate("body B: the two edge graphs differ")
    print("mono-unstable bodies: %d vertices (A);  %d faces with %d vertices (B)" % (res_a["V"], res_b["F"], res_b["V"]))
    print(json.dumps({"interval": ["7", str(res_a["V"])]}))


main()
