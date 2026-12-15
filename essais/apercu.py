# Trace les ordres de dessin du widget (anneau, cadrans) pour les regarder. Échelle 4.
import json, sys
from PIL import Image, ImageDraw, ImageFont
E = 4
data = json.load(open(sys.argv[1], encoding="utf-8"))
GRAS = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
NORMAL = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
def rgba(c):
    h = c["hex"].lstrip("#")
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), round(255 * c.get("alpha", 1)))
def tracer(img_def, fond):
    W, H = round(img_def["l"] * E), round(img_def["h"] * E)
    base = Image.new("RGBA", (W, H), fond)
    etat = {"fill": (0, 0, 0, 255), "stroke": (0, 0, 0, 255), "lw": 1, "font": ("regular", 12), "tc": (0, 0, 0, 255), "path": None}
    for m, a in img_def["ops"]:
        if m == "setFillColor": etat["fill"] = rgba(a[0])
        elif m == "setStrokeColor": etat["stroke"] = rgba(a[0])
        elif m == "setLineWidth": etat["lw"] = a[0]
        elif m == "setFont": etat["font"] = (a[0]["nom"], a[0]["taille"])
        elif m == "setTextColor": etat["tc"] = rgba(a[0])
        elif m == "addPath": etat["path"] = a[0]["lignes"]
        elif m == "strokePath":
            couche = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(couche)
            for ligne in etat["path"]:
                d.line([(x * E, y * E) for x, y in ligne], fill=etat["stroke"], width=round(etat["lw"] * E), joint="curve")
            base = Image.alpha_composite(base, couche)
        elif m == "fillEllipse":
            r = a[0]; couche = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            ImageDraw.Draw(couche).ellipse([r["x"] * E, r["y"] * E, (r["x"] + r["width"]) * E, (r["y"] + r["height"]) * E], fill=etat["fill"])
            base = Image.alpha_composite(base, couche)
        elif m == "drawTextInRect":
            s, r = a; nom, taille = etat["font"]
            f = ImageFont.truetype(GRAS if ("bold" in nom.lower() or "semibold" in nom.lower()) else NORMAL, round(taille * E))
            d = ImageDraw.Draw(base)
            d.text(((r["x"] + r["width"] / 2) * E, r["y"] * E), s, font=f, fill=etat["tc"], anchor="ma")
            # cadre du rectangle de texte, en pointillé discret, pour juger le calage
            d.rectangle([r["x"] * E, r["y"] * E, (r["x"] + r["width"]) * E - 1, (r["y"] + r["height"]) * E - 1], outline=(255, 255, 255, 38))
        elif m in ("setTextAlignedCenter",): pass
        else: raise SystemExit("ordre non géré : " + m)
    return base
FONDS = {"grand": [(20, 20, 19, 255), (29, 28, 26, 255), (29, 28, 26, 255), (29, 28, 26, 255)], "verrou": [(59, 58, 55, 255)]}
lignes = []
for nom, imgs in data.items():
    fonds = FONDS["verrou" if nom.startswith("verrou") else "grand"]
    lignes.append((nom, [tracer(i, fonds[k]) for k, i in enumerate(imgs)]))
marge = 24
L = max(sum(i.width for i in ims) + marge * (len(ims) + 1) for _, ims in lignes)
Htot = sum(max(i.height for i in ims) + marge + 40 for _, ims in lignes) + marge
planche = Image.new("RGBA", (L, Htot), (10, 10, 10, 255)); d = ImageDraw.Draw(planche); y = marge
f = ImageFont.truetype(NORMAL, 26)
for nom, ims in lignes:
    d.text((marge, y), nom, font=f, fill=(200, 200, 200, 255)); y += 40; x = marge
    for im in ims:
        planche.paste(im, (x, y)); x += im.width + marge
    y += max(i.height for i in ims) + marge
planche.convert("RGB").save(sys.argv[2])
print("planche", planche.size)
