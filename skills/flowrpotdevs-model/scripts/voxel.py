"""voxel: a part model (model.json) turned into high-resolution voxel art, painted cube by cube.

    python voxel.py MODEL.json --out OUT [--vox 0.2] [--round 1.4] [--studs] [--veins] [--no-teeth]

Usually run through `flowrpot_model.py voxel`, which also builds the Blender scene. Steps:

1. Strip the model's studs and voxelise each moving group (the body and every jointed part with
   its children) in the built pose, on a grid that is symmetric in x so left and right match.
2. Round the body masses (a Gaussian blur of each group's body voxels, threshold 0.5).
3. Geometry layers: a one-voxel rim round plates, grooves across belly and throat plates, and
   with --studs raised 2x2 voxel studs on the hide and plates.
4. The mouth, when the model has a snout and a jointed jaw: tooth blocks on the lip line that
   close into sockets in the other jaw, fangs in front of the jaw, a dark gum floor and roof.
5. Paint every surface cube: a tone ramp from light and cavity, scales, bands, shield rims,
   bright tips and rings on horns and claws, bone rings, optional wing veins, speckle, glow
   cores toward white, slit pupils, nostrils and glow spill on the cubes round glowing parts.
6. Clip check: every pose of the reveal and the idle, each moving group's cubes against the rest.

Writes OUT/voxels.npz (for voxel_blend.py), OUT/voxel_stats.json and OUT/clip_report.json.
Coordinates are Roblox studs (+Y up, +Z front). Needs numpy and scipy.
"""
from __future__ import annotations

import argparse
import colorsys
import json
import sys
import time
from pathlib import Path

import numpy as np
from scipy import ndimage as ndi

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import studkit as sk  # noqa: E402

# ----------------------------------------------------------------------------- categories
ORDER = ["body", "membrane", "plate", "detail", "socket", "glow", "eye"]   # later wins a shared cube


def category(p: dict) -> str:
    if p.get("voxel", {}).get("category") in ORDER:          # a part can set it outright
        return p["voxel"]["category"]
    n = p["name"].lower()
    if any(w in n for w in ("eye", "pupil", "iris")) and not any(w in n for w in ("socket", "brow", "lid", "ridge")):
        return "eye"
    if p.get("material") == "Neon":
        return "glow"
    if "socket" in n:
        return "socket"
    if "membrane" in n:
        return "membrane"
    if any(w in n for w in ("plate", "shield")):
        return "plate"
    if any(w in n for w in ("spike", "horn", "claw", "fang", "crest", "brow", "blade", "knuckle", "finger", "spar")):
        return "detail"
    return "body"


def kind(p: dict) -> str:
    if "kind" in p.get("voxel", {}):                          # "pointed", "bone", "bands", "shield", "brow" or ""
        return p["voxel"]["kind"]
    n = p["name"].lower()
    for w in ("horn", "spike", "claw", "fang", "blade", "crest"):
        if w in n:
            return "pointed"
    if any(w in n for w in ("finger", "spar", "knuckle")):
        return "bone"
    if "belly" in n or "throat" in n or "chest plate" in n:
        return "bands"
    if "shield" in n:
        return "shield"
    if "brow" in n:
        return "brow"
    return ""


def glows(p: dict) -> bool:
    return p.get("material") == "Neon" or "glow" in p["name"].lower()


# ----------------------------------------------------------------------------- colour
def hex_rgb(h):
    h = h.lstrip("#")
    return np.array([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)])


def hls_hex(h, light, sat):
    r, g, b = colorsys.hls_to_rgb(h, light, sat)
    return "#%02X%02X%02X" % (round(r * 255), round(g * 255), round(b * 255))


def ramp(hexc: str, steps=(-3, -2, -1, 0, 1, 2, 3)) -> np.ndarray:
    """Hue-shifted tone ramp: shadows cooler and more saturated, lights warmer and paler."""
    r, g, b = hex_rgb(hexc)
    h, l, s = colorsys.rgb_to_hls(r, g, b)
    out = []
    for k in steps:
        hh = (h + (-0.018 * k if k < 0 else -0.012 * k)) % 1.0   # shadows toward blue, lights toward pink
        ll = min(0.97, max(0.03, l * (1 + 0.17 * k) + (0.025 * k if k > 0 else 0)))
        ss = min(1.0, max(0.0, s * (1 - 0.06 * k)))
        out.append(colorsys.hls_to_rgb(hh, ll, ss))
    return np.array(out)


# ----------------------------------------------------------------------------- voxelise
def winding_chunked(pts, V, F, chunk=6000):
    out = np.empty(len(pts))
    for i in range(0, len(pts), chunk):
        out[i:i + chunk] = sk.winding(pts[i:i + chunk], V, F)
    return out


DEFAULTS = {"vox": 0.2, "round": 1.4, "seed": 7, "studs": False, "teeth": True, "veins": False, "glowHex": None}


def settings(spec: dict, **given) -> dict:
    """The build settings: an argument that is not None wins, then the model's own "voxel" block
    (so each model keeps its look as data), then DEFAULTS."""
    own = spec.get("voxel", {}) if isinstance(spec.get("voxel"), dict) else {}
    return {k: (given.get(k) if given.get(k) is not None else own.get(k, d)) for k, d in DEFAULTS.items()}


def build(model, out, vox=None, round_=None, seed=None, studs=None, teeth=None, veins=None, glow_hex=None) -> dict:
    t0 = time.time()
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    spec = sk.load(model)
    cfg = settings(spec, vox=vox, round=round_, seed=seed, studs=studs, teeth=teeth, veins=veins, glowHex=glow_hex)
    v, round_, studs, teeth, veins, glow_hex = (cfg[k] for k in ("vox", "round", "studs", "teeth", "veins", "glowHex"))
    rng = np.random.default_rng(cfg["seed"])
    print("settings", json.dumps(cfg))

    sk.strip_studs(spec)
    rig = sk.Rig(spec)
    man = sk.rig_manifest(spec, rig)        # bones for animation: one per joint, plus Root
    mats = rig.posed({})
    parts = list(spec["parts"])
    name = spec.get("species") or spec.get("name") or Path(model).stem
    lo, hi = rig.bounds(mats)
    lo = lo - 3 * v
    hi = hi + 3 * v
    K = int(np.ceil(max(abs(lo[0]), abs(hi[0])) / v))
    lo[0], hi[0] = -K * v, K * v
    dims = np.ceil((hi - lo) / v).astype(int)
    dims[0] = 2 * K
    print("grid", dims, "cells", int(np.prod(dims)))

    groups = sorted({rig.driver(p["id"]) or "root" for p in parts}, key=str)
    gidx = {g: i for i, g in enumerate(groups)}
    label = np.full(dims, -1, np.int16)      # part index
    prio = np.full(dims, -1, np.int8)
    offs = np.array([[dx, dy, dz] for dx in (-.25, .25) for dy in (-.25, .25) for dz in (-.25, .25)]) * v

    for pi, p in enumerate(parts):
        if teeth and "fang" in p["name"].lower():
            continue                                            # fangs are generated with the teeth
        W = rig.world(mats, p["id"])
        F = rig.faces[p["id"]]
        a0 = np.maximum(np.floor((W.min(0) - lo) / v).astype(int) - 1, 0)
        a1 = np.minimum(np.ceil((W.max(0) - lo) / v).astype(int) + 1, dims)
        ii, jj, kk = np.meshgrid(*[np.arange(a0[d], a1[d]) for d in range(3)], indexing="ij")
        idx = np.stack([ii.ravel(), jj.ravel(), kk.ravel()], 1)
        centres = lo + (idx + 0.5) * v
        pts = (centres[:, None, :] + offs[None]).reshape(-1, 3)
        w = winding_chunked(pts, W, F).reshape(len(idx), 8)
        frac = (w > 0.5).mean(1)
        cat = category(p)
        need = 0.5 if cat in ("body", "plate") else 0.125      # thin details keep any touched voxel
        hit = idx[frac >= need]
        pr = ORDER.index(cat)
        sel = prio[hit[:, 0], hit[:, 1], hit[:, 2]] <= pr
        hit = hit[sel]
        label[hit[:, 0], hit[:, 1], hit[:, 2]] = pi
        prio[hit[:, 0], hit[:, 1], hit[:, 2]] = pr
    print(f"voxelised {int((label >= 0).sum())} voxels in {time.time() - t0:.1f}s")

    pcat = np.array([ORDER.index(category(p)) for p in parts])
    pgroup = np.array([gidx[rig.driver(p["id"]) or "root"] for p in parts])
    filled = label >= 0
    grp = np.where(filled, pgroup[np.maximum(label, 0)], -1)

    # ---- round the body masses per group (fillets between links, softened box corners)
    if round_ > 0:
        add = np.zeros(dims, bool)
        for g in range(len(groups)):
            body = (grp == g) & (pcat[np.maximum(label, 0)] <= ORDER.index("plate"))
            if not body.any():
                continue
            sm = ndi.gaussian_filter(body.astype(np.float32), round_)
            rounded = sm > 0.5
            add |= rounded & ~filled
            # carve: remove body voxels the rounding drops (corners), never details
            carve = body & ~rounded & (pcat[np.maximum(label, 0)] == ORDER.index("body"))
            label[carve] = -1
        filled = label >= 0
        # new fillet voxels take the label of the nearest body voxel
        _, near = ndi.distance_transform_edt(~filled, return_indices=True)
        nl = label[near[0], near[1], near[2]]
        label[add] = nl[add]
        filled = label >= 0
        grp = np.where(filled, pgroup[np.maximum(label, 0)], -1)
    print("after rounding", int(filled.sum()))

    # ---- geometry layers: plate rims, belly grooves, optional voxel studs
    def surface_normals(filled):
        nb = ndi.binary_erosion(filled, structure=ndi.generate_binary_structure(3, 1), border_value=0)
        surf = filled & ~nb
        g = np.gradient(ndi.gaussian_filter(filled.astype(np.float32), 1.3))
        S = np.argwhere(surf)
        nn = -np.stack([g[0][surf], g[1][surf], g[2][surf]], 1)
        nn /= np.maximum(np.linalg.norm(nn, axis=1, keepdims=True), 1e-6)
        return surf, S, nn

    def step_out(S, nn):
        st = np.zeros_like(S)
        axd = np.argmax(np.abs(nn), 1)
        st[np.arange(len(S)), axd] = np.sign(nn[np.arange(len(S)), axd]).astype(int)
        return S + st

    def add_vox(T, labs):
        ok = np.all((T >= 0) & (T < dims), 1)
        T, labs = T[ok], labs[ok]
        free = label[T[:, 0], T[:, 1], T[:, 2]] < 0
        label[T[free, 0], T[free, 1], T[free, 2]] = labs[free]
        return int(free.sum())

    surf0, S0, n0 = surface_normals(label >= 0)
    lab0 = label[surf0]
    cat0 = pcat[lab0]
    kind_names = np.array([kind(p) for p in parts])
    # rims: plate voxels next to body voxels rise one voxel, a lip round every shield and plate
    bodyv = (label >= 0) & (pcat[np.maximum(label, 0)] == ORDER.index("body"))
    near_body = ndi.binary_dilation(bodyv, iterations=2)[surf0]
    rim = (cat0 == ORDER.index("plate")) & near_body
    added_rim = add_vox(step_out(S0[rim], n0[rim]), lab0[rim])
    # belly, throat and chest plates: carve a groove every third row
    q0 = S0
    bw0 = np.where(np.abs(n0[:, 1]) > 0.6, q0[:, 2], q0[:, 1])
    groove = (kind_names[lab0] == "bands") & (np.mod(bw0, 3) == 0) & ~rim
    label[S0[groove, 0], S0[groove, 1], S0[groove, 2]] = -1
    added_studs = 0
    if studs:
        axd = np.argmax(np.abs(n0), 1)
        u0 = np.where(axd == 0, q0[:, 2], q0[:, 0])
        w0 = np.where(axd == 1, q0[:, 2], q0[:, 1])
        host = (cat0 == ORDER.index("body")) | (cat0 == ORDER.index("plate"))
        nub = host & np.isin(np.mod(u0, 4), (1, 2)) & np.isin(np.mod(w0, 4), (1, 2)) & ~groove & (n0[:, 1] > -0.5)
        added_studs = add_vox(step_out(S0[nub], n0[nub]), lab0[nub])
    print(f"geometry layers: rim +{added_rim}, grooves -{int(groove.sum())}, studs +{added_studs}")

    # ---- the colours of the mouth and glow, from the dominant glow colour (or --glow-hex)
    nvox = np.bincount(label[label >= 0].ravel(), minlength=len(parts))
    glow_parts = [i for i, p in enumerate(parts) if pcat[i] == ORDER.index("glow")]
    if not glow_hex:
        tally = {}
        for i in glow_parts:
            tally[parts[i]["hex"].upper()] = tally.get(parts[i]["hex"].upper(), 0) + int(nvox[i])
        glow_hex = max(tally, key=tally.get) if tally else None
    hue_hex = glow_hex or max(parts, key=lambda p: nvox[parts.index(p)])["hex"]
    hh = colorsys.rgb_to_hls(*hex_rgb(hue_hex))[0]
    mouth_hex, gum_hex, tooth_hex = hls_hex(hh, 0.22, 0.48), hls_hex(hh, 0.12, 0.50), hls_hex(hh, 0.90, 0.40)
    print(f"glow {glow_hex}, mouth {mouth_hex}, gum {gum_hex}, teeth {tooth_hex}")

    # ---- mouth: interlocking tooth blocks and a dark gum lining (no painted teeth)
    # Upper teeth hang from the snout into sockets in the jaw's top layers, lower teeth rise from the
    # jaw into sockets in the snout, inside the lip line so the closed mouth hides them.
    tooth_tone = np.zeros(dims, np.float32)
    names = [p["name"].lower() for p in parts]
    snouts = [i for i, n in enumerate(names) if any(w in n for w in ("snout", "muzzle", "upper jaw")) and pcat[i] <= ORDER.index("plate")]
    jaws = [i for i, n in enumerate(names) if "jaw" in n and "upper jaw" not in n and pcat[i] <= ORDER.index("plate")
            and rig.driver(parts[i]["id"]) is not None]
    sn_i = max(snouts, key=lambda i: nvox[i]) if snouts else None
    jw_i = max(jaws, key=lambda i: nvox[i]) if jaws else None
    mouth = {"teeth": False}
    up_i = dn_i = -99
    if teeth and sn_i is not None and jw_i is not None and pgroup[sn_i] != pgroup[jw_i]:
        mouth_glow = [i for i in glow_parts if any(w in names[i] for w in ("jaw", "mouth", "tongue"))]

        def synth(nm, hexc, like, cat):
            nonlocal pcat, pgroup
            parts.append({"id": "S" + str(len(parts)), "name": nm, "hex": hexc, "material": "SmoothPlastic"})
            pcat = np.append(pcat, ORDER.index(cat))
            pgroup = np.append(pgroup, pgroup[like])
            return len(parts) - 1

        up_i = synth("Upper teeth", tooth_hex, sn_i, "detail")
        dn_i = synth("Lower teeth", tooth_hex, jw_i, "detail")
        roof_i = synth("Mouth roof", mouth_hex, sn_i, "plate")
        floor_i = synth("Mouth floor", mouth_hex, jw_i, "plate")
        jaw = label == jw_i
        jt = int(np.nonzero(jaw.any((0, 2)))[0].max())
        sb = int(np.nonzero((label == sn_i).any((0, 2)))[0].min())
        st2 = ndi.generate_binary_structure(2, 1)
        F = ndi.binary_fill_holes(jaw[:, jt, :])
        F2 = ndi.binary_erosion(ndi.binary_erosion(F, st2), st2)
        Fall = ndi.binary_fill_holes(jaw.any(1))         # the jaw's full outline (rounding shaves its top layer)
        ring = Fall & ~ndi.binary_erosion(Fall, st2)      # the lip: the outline's outer ring
        ii, kk = np.nonzero(ring)
        zs = np.nonzero(Fall.any(0))[0]
        keep = kk >= zs.min() + 0.3 * (zs.max() - zs.min())      # none at the hinge end
        ii, kk = ii[keep], kk[keep]
        along = np.floor(np.abs(ii - (K - 0.5))).astype(int) + kk  # symmetric left and right
        free = {jw_i, sn_i, -1, *mouth_glow}              # a tooth may replace these, never another part
        root_g = pgroup[sn_i]
        n_up = n_dn = 0
        for x_, z_, a_ in zip(ii, kk, along):
            if abs(x_ - (K - 0.5)) < 2 and z_ >= zs.max() - 1:
                continue                                 # front centre stays open (no fused pair)
            col = label[x_, :, z_]
            if a_ % 3 == 0:                              # upper tooth: grows down from the lowest snout-side cube
                ys = [y for y in range(jt - 2, sb + 4) if col[y] >= 0 and pgroup[col[y]] == root_g and col[y] not in mouth_glow]
                if not ys:
                    continue
                cells, tid = [min(ys) - 1, min(ys) - 2], up_i
            elif a_ % 3 == 2:                            # lower tooth: grows up from the highest jaw cube
                ys = [y for y in range(jt - 3, sb + 2) if col[y] == jw_i]
                if not ys:
                    continue
                cells, tid = [max(ys) + 1, max(ys) + 2], dn_i
            else:
                continue
            if all(0 <= y_ < dims[1] and label[x_, y_, z_] in free for y_ in cells):
                for k_, y_ in enumerate(cells):
                    label[x_, y_, z_] = tid
                    tooth_tone[x_, y_, z_] = 0.4 if k_ == 0 else 1.8
                n_up += tid == up_i
                n_dn += tid == dn_i
        # fangs: hang from the snout's overhang just in front of the jaw, 2 wide at the root, 1 at the tip,
        # at 0.65 and 0.85 of the jaw's half-width
        Wj = rig.world(mats, parts[jw_i]["id"])
        hw = float(np.abs(Wj[Wj[:, 2] > Wj[:, 2].max() - 0.4][:, 0]).max())
        zfront = min(int(zs.max()) + 1, dims[2] - 1)
        n_fang = 0
        for sx in (-1, 1):
            xc = [int(np.floor((sx * f * hw) / v + K)) for f in (0.65, 0.85)]
            rows = [(sb, xc), (sb - 1, xc), (sb - 2, xc[:1]), (sb - 3, xc[:1])]
            for k_, (y_, xs_) in enumerate(rows):
                for x_ in xs_:
                    if label[x_, y_, zfront] in free:
                        label[x_, y_, zfront] = up_i
                        tooth_tone[x_, y_, zfront] = 0.3 + 0.55 * k_
                        n_fang += 1
        lin_f = F2 & (label[:, jt, :] == jw_i)
        label[:, jt, :][lin_f] = floor_i
        roofm = ndi.binary_erosion(ndi.binary_fill_holes((label[:, sb, :] >= 0)), st2) & (label[:, sb, :] == sn_i)
        label[:, sb, :][roofm] = roof_i
        mouth = {"teeth": True, "snout": parts[sn_i]["name"], "jaw": parts[jw_i]["name"], "upperTeeth": int(n_up),
                 "lowerTeeth": int(n_dn), "fangVoxels": n_fang, "floorVoxels": int(lin_f.sum()), "roofVoxels": int(roofm.sum())}
        print(f"mouth: {n_up} upper teeth, {n_dn} lower teeth, fang voxels {n_fang}, floor {int(lin_f.sum())}, "
              f"roof {int(roofm.sum())}, jaw top y{jt}, snout bottom y{sb}")
    elif teeth:
        print("mouth: no snout + jointed jaw pair found (names with 'snout'/'muzzle' and 'jaw'), no teeth built")
    filled = label >= 0
    grp = np.where(filled, pgroup[np.maximum(label, 0)], -1)

    # ---- surface voxels, normals, cavity
    occ = filled.astype(np.float32)
    nb = ndi.binary_erosion(filled, structure=ndi.generate_binary_structure(3, 1), border_value=0)
    surf = filled & ~nb
    sm1 = ndi.gaussian_filter(occ, 1.3)
    gx, gy, gz = np.gradient(sm1)
    S = np.argwhere(surf)
    n = -np.stack([gx[surf], gy[surf], gz[surf]], 1)
    n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-6)
    cav = ndi.gaussian_filter(occ, 3.0)[surf] - 0.5          # >0 crevice, <0 convex edge
    lab = label[surf]
    pos = lo + (S + 0.5) * v                                   # Roblox studs, built pose
    print("surface voxels", len(S))

    L = np.array([0.35, 0.85, 0.45])
    L /= np.linalg.norm(L)
    lam = n @ L
    tone = 1.35 * (lam - 0.20) - 4.0 * cav + 0.25
    is_tooth = np.isin(lab, (up_i, dn_i))
    tone = np.where(is_tooth, tooth_tone[surf] + 0.5 * (lam - 0.2), tone)

    # ---- pattern layers
    cat_s = pcat[lab]
    kind_s = np.array([kind(parts[i]) for i in range(len(parts))])[lab]
    q = np.floor(pos / v).astype(int)
    ax = np.argmax(np.abs(n), 1)            # dominant normal axis
    u2 = np.where(ax == 0, q[:, 2], q[:, 0])  # 2D voxel coords on the face plane
    w2 = np.where(ax == 1, q[:, 2], q[:, 1])

    # scales on body hide: 6x4 cells, alternate rows offset; dark lower edge, light upper edge
    body = cat_s == ORDER.index("body")
    row = np.floor_divide(w2, 4)
    wi = np.mod(w2, 4)
    ui = np.mod(u2 + 3 * (row % 2), 6)
    scale_edge = (wi == 0) & (ui > 0)
    scale_side = (ui == 0) & (wi > 0)
    scale_hi = (wi == 3) & np.isin(ui, (1, 2))
    tone += np.where(body & scale_edge, -1.0, 0) + np.where(body & scale_side, -0.5, 0) + np.where(body & scale_hi, 0.7, 0)

    # belly, throat and chest plates: segment bands across their length
    bands = kind_s == "bands"
    bw = np.where(np.abs(n[:, 1]) > 0.6, q[:, 2], q[:, 1])
    tone += np.where(bands & (np.mod(bw, 3) == 0), -1.1, 0) + np.where(bands & (np.mod(bw, 3) == 1), 0.55, 0)

    # shields: a raised rim (outer ring lighter) and a darker inner field
    shield = kind_s == "shield"
    tone += np.where(shield, np.where(cav < -0.06, 0.9, -0.25), 0)

    # pointed parts and bones: gradient to a bright tip, rings every 3 voxels along the part
    pointed = kind_s == "pointed"
    bone = kind_s == "bone"
    along = np.zeros(len(S))
    for i, p in enumerate(parts):
        m = lab == i
        if not m.any() or kind(p) not in ("pointed", "bone") or p["id"] not in mats:
            continue
        R = mats[p["id"]][:3, :3]
        axis = R[:, 1] if kind(p) == "pointed" else R[:, int(np.argmax(p["localDimensions"]))]
        c = mats[p["id"]][:3, 3]
        s = (pos[m] - c) @ axis
        rngs = np.ptp(s) or 1.0
        along[m] = (s - s.min()) / rngs
    ringk = np.mod(np.floor(along * 9), 3) == 0
    tone += np.where(pointed, 3.4 * (along - 0.35) + np.where(ringk & (along < 0.8), -0.7, 0), 0)
    tone += np.where(bone, np.where(np.mod(q[:, 0] + q[:, 1], 5) == 0, -0.6, 0.25), 0)

    # wing membranes (--veins): lighter toward the hem, dark veins radiating from the wing's knuckle
    # (a part named "knuckle" in the same moving group, else the group's hinge)
    n_vein = 0
    mem = cat_s == ORDER.index("membrane")
    if veins and mem.any():
        sgrp = pgroup[lab]
        for g in np.unique(sgrp[mem]):
            ms = mem & (sgrp == g)
            kn = [p for i, p in enumerate(parts[:len(spec["parts"])]) if "knuckle" in names[i] and pgroup[i] == g]
            if kn:
                kc = mats[kn[0]["id"]][:3, 3]
            elif groups[g] in rig.joints:
                kc = np.asarray(rig.joints[groups[g]]["pivot"], float)
            else:
                continue
            d = pos[ms] - kc
            ang = np.degrees(np.arctan2(-d[:, 1], np.abs(d[:, 0])))
            dist = np.linalg.norm(d[:, :2], axis=1)
            vein = np.abs(np.mod(ang + 6, 13) - 6.5) < (0.55 * v / np.maximum(dist, v) * 57.3 * 1.2)
            t = tone[ms]
            t += 1.3 * (dist / max(dist.max(), 1e-6)) - 0.5
            t[vein] -= 1.4
            tone[ms] = t
            n_vein += int(vein.sum())
        print("wing veins: membrane cubes darkened", n_vein)

    # speckle: posterised tone with dithered borders and rare flecks
    tone += np.where(is_tooth, 0, rng.uniform(-0.25, 0.25, len(S)))
    fleck = rng.random(len(S))
    tone += np.where(is_tooth, 0, np.where(fleck < 0.025, 1.0, 0) + np.where(fleck > 0.975, -1.0, 0))
    ti = np.clip(np.rint(tone), -3, 3).astype(int) + 3

    # ---- colours
    ramps = {h: ramp(h) for h in sorted({p["hex"] for p in parts})}
    col_rgb = np.zeros((len(S), 3))
    for i, p in enumerate(parts):
        m = lab == i
        if m.any():
            col_rgb[m] = ramps[p["hex"]][ti[m]]
    glow = np.zeros(len(S))
    gum = hex_rgb(gum_hex)
    if sn_i is not None:                             # nostrils: two dark cubes on the snout top, near its tip
        m = lab == sn_i
        top = m & (n[:, 1] > 0.6)
        if top.any():
            zf = pos[top, 2].max()
            hs = float(np.abs(rig.world(mats, parts[sn_i]["id"])[:, 0]).max())
            nose = top & (pos[:, 2] > zf - 2.5 * v) & (np.abs(np.abs(pos[:, 0]) - 0.45 * hs) < 0.5 * v)
            col_rgb[nose] = gum

    glowing = np.array([pcat[i] == ORDER.index("glow") or (pcat[i] == ORDER.index("eye") and glows(p)) for i, p in enumerate(parts)])
    gm = glowing[lab]
    # glow core: cubes with more glowing neighbours are brighter, toward white
    gfield = np.zeros(dims, np.float32)
    gfield[filled & glowing[np.maximum(label, 0)]] = 1
    gcore = ndi.gaussian_filter(gfield, 1.0)[surf]
    for i, p in enumerate(parts):
        m = (lab == i) & gm
        if not m.any():
            continue
        base = hex_rgb(p["hex"])
        k = np.clip((gcore[m] - 0.3) * 1.6, 0, 1)[:, None]
        col_rgb[m] = base * (1 - 0.55 * k) + np.array([1.0, 0.93, 1.0]) * 0.55 * k
        glow[m] = 1.0
    # eyes: a dark slit pupil down the middle of the front faces
    for i, p in enumerate(parts):
        if category(p) != "eye" or p["id"] not in mats:
            continue
        m = lab == i
        cx = mats[p["id"]][:3, 3][0]
        slit = m & (np.abs(pos[:, 0] - cx) < 0.6 * v) & (n[:, 2] > 0.3)
        col_rgb[slit] = gum
        glow[slit] = 0.0

    # glow spill on the cubes round glowing parts; the mouth floor gets a faint tint and no light
    spill = ndi.gaussian_filter(gfield, 1.8)[surf]
    jawtop = np.zeros(len(S), bool)
    if mouth["teeth"]:
        jg = grp == pgroup[jw_i]                     # top cube of each jaw column (normals fail under the glow bar)
        top_g = jg & ~np.concatenate([jg[:, 1:, :], np.zeros_like(jg[:, :1, :])], 1)
        jawtop = top_g[surf] & np.isin(lab, (jw_i, floor_i))
        gramp = ramp(mouth_hex)
        col_rgb[jawtop] = gramp[np.clip(ti[jawtop] - 1, 0, 6)]
    gcol = hex_rgb(glow_hex) if glow_hex else None
    if gcol is not None:
        jt_t = np.clip(spill[jawtop] * 0.6, 0, 0.18)[:, None]
        col_rgb[jawtop] = col_rgb[jawtop] * (1 - jt_t) + gcol * jt_t
        sp = (~gm) & (spill > 0.04) & ~is_tooth & ~jawtop
        s = np.clip(spill[sp] * 2.2, 0, 0.6)[:, None]
        col_rgb[sp] = col_rgb[sp] * (1 - s) + (gcol * 1.15) * s
        glow[sp] = np.clip(spill[sp] * 0.9, 0, 0.35)

    col_rgb = np.clip(col_rgb, 0.0, 1.0)

    # ---- exposed faces (6 directions) per group
    face_dirs = [(1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)]
    sidx = -np.ones(dims, np.int64)
    sidx[surf] = np.arange(len(S))
    quads, fcol, fglow, fgrp, fdir = [], [], [], [], []
    pad = np.pad(filled, 1)
    gpad = np.pad(grp, 1, constant_values=-2)
    for d, (dx, dy, dz) in enumerate(face_dirs):
        nbr = pad[1 + dx:1 + dx + dims[0], 1 + dy:1 + dy + dims[1], 1 + dz:1 + dz + dims[2]]
        same_g = gpad[1 + dx:1 + dx + dims[0], 1 + dy:1 + dy + dims[1], 1 + dz:1 + dz + dims[2]]
        exposed = surf & (~nbr | (same_g != grp))
        E = np.argwhere(exposed)
        quads.append(E)
        fdir.append(np.full(len(E), d, np.int8))
        fcol.append(col_rgb[sidx[exposed]])
        fglow.append(glow[sidx[exposed]])
        fgrp.append(grp[exposed])
    cells = np.concatenate(quads)

    # ---- what the Blender scene needs: names, joints, framing
    bone_of = {(b["joint"] or "root"): b for b in man["bones"]}
    gnames = {g: (f"{name} body" if g == "root" else f"{name} {bone_of[g]['name']}") for g in groups}
    fl = np.argwhere(filled)
    vlo, vhi = lo + fl.min(0) * v, lo + (fl.max(0) + 1) * v
    eyes = [mats[p["id"]][:3, 3] for p in parts[:len(spec["parts"])] if category(p) == "eye" and p["id"] in mats]
    meta = {"name": name, "groupNames": gnames, "bounds": [vlo.tolist(), vhi.tolist()],
            "eyeCentre": np.mean(eyes, 0).tolist() if eyes else None,
            "bones": [{"name": b["name"], "group": b["joint"] or "root", "parent": b["parent"], "role": b["role"],
                       "side": b["side"], "pivot": b["pivot"], "axis": b["axis"]} for b in man["bones"]]}
    man["voxel"] = {"meshes": {bone_of[g]["name"]: gnames[g] for g in groups}, "settings": cfg,
                    "note": "one mesh per bone, every vertex weighted 1.0 to its bone (vertex group = bone name)"}
    (out / "rig.json").write_text(json.dumps(man, indent=1), encoding="utf-8", newline="\n")
    print("rig.json: " + man["summary"])
    joints = {g: rig.joints[g] for g in groups if g in rig.joints}
    np.savez_compressed(out / "voxels.npz", vox=v, lo=lo, groups=np.array(groups), dims=dims, cells=cells,
                        dirs=np.concatenate(fdir), colors=np.concatenate(fcol).astype(np.float32),
                        glow=np.concatenate(fglow).astype(np.float32), group=np.concatenate(fgrp).astype(np.int16),
                        joints=json.dumps(joints), meta=json.dumps(meta))

    # ---- clip check on the voxels: every pose of the reveal and idle, each moving group against the rest
    clip = {}
    for g in groups:
        if g not in rig.joints:
            continue
        mine = np.argwhere(grp == gidx[g])
        others = filled & (grp != gidx[g])
        depth_in = ndi.distance_transform_edt(others) * v      # how deep a cell sits inside the others
        cen = lo + (mine + 0.5) * v
        worst, worst_pose, hits_at_worst = 0.0, "", 0
        for pname, ang in rig.sweep_poses(step=0.05):
            dlt = rig.deltas(ang)[g]
            pc = cen @ dlt[:3, :3].T + dlt[:3, 3]
            ci = np.floor((pc - lo) / v).astype(int)
            ok = np.all((ci >= 0) & (ci < dims), 1)
            dd = depth_in[ci[ok, 0], ci[ok, 1], ci[ok, 2]]
            hits = dd > 0
            dmax = float(dd.max()) if hits.any() else 0.0
            if dmax > worst:
                worst, worst_pose, hits_at_worst = dmax, pname, int(hits.sum())
        clip[bone_of[g]["name"]] = {"deepestStuds": round(worst, 3), "pose": worst_pose, "voxelsInside": hits_at_worst}
    (out / "clip_report.json").write_text(json.dumps(clip, indent=2), encoding="utf-8", newline="\n")
    print("CLIP", json.dumps(clip))
    stats = {"model": name, "vox": v, "round": round_, "studs": bool(studs), "veins": bool(veins), "teeth": bool(teeth),
             "grid": dims.tolist(), "bones": [b["name"] for b in man["bones"]],
             "voxels": int(filled.sum()), "surface": len(S), "faces": int(len(cells)), "triangles_raw": int(2 * len(cells)),
             "groups": gnames, "colours": int(len(np.unique(np.round(np.concatenate(fcol) * 255).astype(int), axis=0))),
             "glowHex": glow_hex, "mouth": mouth, "worstClipStuds": max([c["deepestStuds"] for c in clip.values()] or [0.0]),
             "seconds": round(time.time() - t0, 1)}
    (out / "voxel_stats.json").write_text(json.dumps(stats, indent=2), encoding="utf-8", newline="\n")
    print(json.dumps({k: stats[k] for k in ("voxels", "faces", "triangles_raw", "colours", "worstClipStuds", "seconds")}))
    return stats


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("model")
    ap.add_argument("--out", required=True)
    ap.add_argument("--vox", type=float, help="cube size in studs (default 0.2)")
    ap.add_argument("--round", type=float, help="rounding of body masses, in cubes (default 1.4; 0 = boxy)")
    ap.add_argument("--seed", type=int, help="speckle seed (default 7)")
    ap.add_argument("--studs", action="store_true", default=None, help="raise 2x2-cube studs on the hide and plates")
    ap.add_argument("--veins", action="store_true", default=None, help="dark veins on wing membranes, from the knuckle")
    ap.add_argument("--no-teeth", action="store_false", dest="teeth", default=None)
    ap.add_argument("--glow-hex", help="glow spill colour (default: the glow colour with the most cubes)")
    a = ap.parse_args(argv)
    build(a.model, a.out, a.vox, a.round, a.seed, a.studs, a.teeth, a.veins, a.glow_hex)


if __name__ == "__main__":
    main()
