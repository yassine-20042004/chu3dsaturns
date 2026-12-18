"""Build 3D-print-ready STL files (one per building) from the TopoExport OBJ.
Usage: python make_print_models.py input.obj outdir [scale_denominator]
Needs: numpy trimesh shapely mapbox-earcut manifold3d matplotlib
"""
import sys, os, csv, math, numpy as np, trimesh
from collections import OrderedDict
from shapely.geometry import Polygon, MultiPolygon, box
from shapely.ops import unary_union
from shapely import affinity

SRC = sys.argv[1] if len(sys.argv) > 1 else "topoexport_3D_modeling.obj"
OUT = sys.argv[2] if len(sys.argv) > 2 else "print_models"
SCALE = float(sys.argv[3]) if len(sys.argv) > 3 else 2000      # 1:2000
BED_X, BED_Y = 190.0, 116.0                                    # Saturn S 196 x 122 mm, minus margin
K = 1000.0 / SCALE                                             # mm of model per metre of site
FLOOR_M = 3.2                                                  # metres per floor (ribs)
PAD, PAD_MARGIN = 1.2, 1.5                                     # base plate thickness / overhang, mm
RIB_OUT, RIB_H = 0.25, 0.35                                    # floor rib protrusion / height, mm
PAR_W, PAR_H = 0.5, 0.5                                        # roof parapet width / height, mm
HVAC, HVAC_H, HVAC_GAP = 1.6, 0.9, 7.0                         # roof unit size / height / spacing, mm

def load(path):
    V = []; objs = OrderedDict(); cur = None
    for ln in open(path):
        if ln.startswith("v "): V.append(list(map(float, ln.split()[1:4])))
        elif ln.startswith("o "): cur = ln.split()[1]; objs[cur] = []
        elif ln.startswith("f "): objs[cur].append([int(t.split("/")[0]) - 1 for t in ln.split()[1:]])
    V = np.array(V); out = {}
    for n, F in objs.items():
        F = np.array(F); idx = np.unique(F); mp = {i: k for k, i in enumerate(idx)}
        out[n] = trimesh.Trimesh(V[idx], np.vectorize(mp.get)(F), process=True)
    return out

def footprint(roof):
    top = roof.faces[roof.face_normals[:, 2] > .99]
    tri = [Polygon(roof.vertices[f][:, :2]).buffer(0) for f in top]
    u = unary_union([t for t in tri if t.area > 0]).buffer(0.02).buffer(-0.02).simplify(0.05)
    if isinstance(u, MultiPolygon): u = max(u.geoms, key=lambda g: g.area)
    return u

def ext(poly, h, z=0.0):
    polys = [poly] if isinstance(poly, Polygon) else list(poly.geoms)
    ms = []
    for p in polys:
        if p.is_empty or p.area < 1e-6: continue
        m = trimesh.creation.extrude_polygon(p, h); m.apply_translation([0, 0, z]); ms.append(m)
    return ms

def build(poly_m, H_m):
    P = affinity.scale(poly_m, K, K, origin=(0, 0)); h = H_m * K
    parts = ext(P.buffer(PAD_MARGIN, join_style=2), PAD)                       # base plate
    parts += ext(P, h, PAD)                                                     # body
    nfl = max(1, round(H_m / FLOOR_M))
    for i in range(1, nfl):                                                     # floor ribs
        parts += ext(P.buffer(RIB_OUT, join_style=2), RIB_H, PAD + i * FLOOR_M * K - RIB_H / 2)
    minside = min(P.bounds[2] - P.bounds[0], P.bounds[3] - P.bounds[1])
    n_units = 0
    if minside >= 6:                                                            # roof parapet
        ring = P.difference(P.buffer(-PAR_W, join_style=2))
        parts += ext(ring, PAR_H, PAD + h)
    if minside >= 15:                                                           # rooftop units
        inner = P.buffer(-3.0, join_style=2); b = inner.bounds
        if not inner.is_empty:
            xs = np.arange(b[0], b[2], HVAC_GAP); ys = np.arange(b[1], b[3], HVAC_GAP)
            for x in xs:
                for y in ys:
                    if n_units >= 30: break
                    s = box(x, y, x + HVAC, y + HVAC)
                    if inner.contains(s):
                        parts += ext(s, HVAC_H, PAD + h + (PAR_H if minside >= 6 else 0) - 0.05); n_units += 1
    m = trimesh.boolean.union(parts, engine="manifold")
    return m, nfl, n_units

def split(mesh):
    b = mesh.bounds; dx, dy = b[1][0] - b[0][0], b[1][1] - b[0][1]
    if dx <= BED_X and dy <= BED_Y: return [("", mesh)]
    if dy <= BED_X and dx <= BED_Y:
        r = mesh.copy(); r.apply_transform(trimesh.transformations.rotation_matrix(math.pi / 2, [0, 0, 1])); return [("", r)]
    nx, ny = math.ceil(dx / BED_X), math.ceil(dy / BED_Y); out = []
    for i in range(nx):
        for j in range(ny):
            x0, x1 = b[0][0] + dx * i / nx, b[0][0] + dx * (i + 1) / nx
            y0, y1 = b[0][1] + dy * j / ny, b[0][1] + dy * (j + 1) / ny
            t = mesh
            for o, n in (([x0, 0, 0], [1, 0, 0]), ([x1, 0, 0], [-1, 0, 0]), ([0, y0, 0], [0, 1, 0]), ([0, y1, 0], [0, -1, 0])):
                t = t.slice_plane(o, n, cap=True)
            out.append(("_tile%s%d" % (chr(65 + i), j + 1), t))
    return out

def main():
    M = load(SRC); roofs = sorted([n for n in M if "Roofs" in n], key=lambda s: int(s.split("mesh")[1]))
    for d in ("1_Grands", "2_Moyens", "3_Petits", "plates"): os.makedirs(os.path.join(OUT, d), exist_ok=True)
    rows = []; items = {"2_Moyens": [], "3_Petits": []}
    for rn in roofs:
        idn = int(rn.split("mesh")[1]); roof = M[rn]
        poly = footprint(roof); cx, cy = poly.centroid.x, poly.centroid.y
        poly_l = affinity.translate(poly, -cx, -cy)
        H = roof.bounds[1][2] + 0.2                                           # base of source mesh is -0.2 m
        longest = max(poly.bounds[2] - poly.bounds[0], poly.bounds[3] - poly.bounds[1])
        cls = "1_Grands" if longest >= 60 else "2_Moyens" if longest >= 20 else "3_Petits"
        mesh, nfl, nu = build(poly_l, H)
        mesh.apply_translation(-np.array([(mesh.bounds[0][0] + mesh.bounds[1][0]) / 2, (mesh.bounds[0][1] + mesh.bounds[1][1]) / 2, 0]))
        files = []
        for suf, t in split(mesh):
            fn = "B%02d_%s%s.stl" % (idn, cls[2:].lower(), suf); t.export(os.path.join(OUT, cls, fn)); files.append(fn)
            if cls in items and not suf: items[cls].append((fn, t))
        ok = all(trimesh.load(os.path.join(OUT, cls, f)).is_watertight for f in files)
        b = mesh.bounds
        rows.append([idn, cls[2:], round(poly.area), round(poly.bounds[2] - poly.bounds[0], 1), round(poly.bounds[3] - poly.bounds[1], 1),
                     round(H, 1), nfl, nu, round(b[1][0] - b[0][0], 1), round(b[1][1] - b[0][1], 1), round(b[1][2] - b[0][2], 1),
                     round(cx, 1), round(cy, 1), ";".join(files), "oui" if ok else "A VERIFIER"])
        print(idn, cls, files, "watertight" if ok else "CHECK")
    with open(os.path.join(OUT, "buildings.csv"), "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f); w.writerow(["id", "classe", "surface_m2", "largeur_m", "longueur_m", "hauteur_m", "etages", "unites_toit", "modele_x_mm", "modele_y_mm", "modele_z_mm", "centre_x_m", "centre_y_m", "fichiers", "etanche"]); w.writerows(rows)
    for cls, lst in items.items():                                              # shelf-pack plates
        lst.sort(key=lambda a: -(a[1].bounds[1][1] - a[1].bounds[0][1])); plates = []; x = y = rowh = 0; cur = []
        for fn, m in lst:
            w_, h_ = m.bounds[1][0] - m.bounds[0][0], m.bounds[1][1] - m.bounds[0][1]
            if x + w_ > BED_X: x = 0; y += rowh + 4; rowh = 0
            if y + h_ > BED_Y: plates.append(cur); cur = []; x = y = rowh = 0
            t = m.copy(); t.apply_translation([x - m.bounds[0][0], y - m.bounds[0][1], 0]); cur.append(t); x += w_ + 4; rowh = max(rowh, h_)
        if cur: plates.append(cur)
        for i, pl in enumerate(plates, 1): trimesh.util.concatenate(pl).export(os.path.join(OUT, "plates", "plaque_%s_%d.stl" % (cls[2:].lower(), i)))
    print("done")
main()
