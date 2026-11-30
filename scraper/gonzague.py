#!/usr/bin/env python3
"""Relève les santons de la série 7 cm des Santons Gonzague (santons-gonzague.com,
atelier de Château-Gombert, Marseille) et les bâtiments et accessoires qui vont
avec : crèches, mas provençaux, étables, accessoires, arbres de la série 7 cm.

Écrit ../data/gonzague.json : un élément par modèle (nom, photo, référence,
prix, rubrique du site, lien, type « santon » ou « decor »). Les identifiants
valent 200000 + l'identifiant de la boutique, pour ne croiser ni Carbonel ni
Escoffier. Les séries Pastel et « Sujets de Noël » ne sont pas reprises.

Uniquement la bibliothèque standard. Une requête toutes les ~0,5 s.
Usage : python3 gonzague.py
"""
import html
import json
import re
import sys
import time
import urllib.request
from pathlib import Path

BASE = "https://www.santons-gonzague.com/"
UA = "Mozilla/5.0 (catalogue familial de santons; usage personnel)"
OUT = Path(__file__).resolve().parent.parent / "data" / "gonzague.json"
ID_OFFSET = 200000
# rubrique du site -> (type, groupe affiché) ; l'ordre fixe le groupe retenu
# quand un modèle est rangé dans plusieurs rubriques
RUBRIQUES = [
    (21, "santon", "Nativité"),
    (30, "santon", "Enfants"),
    (34, "santon", "Femmes"),
    (36, "santon", "Hommes"),
    (40, "santon", "Métiers"),
    (32, "santon", "Animaux"),
    (69, "decor", "Étables"),
    (68, "decor", "Mas provençaux"),
    (55, "decor", "Crèches"),
    (57, "decor", "Accessoires des métiers"),
    (58, "decor", "Petits accessoires"),
    (59, "decor", "Décoration"),
    (42, "decor", "Accessoires"),
    (66, "decor", "Arbres"),
]
_last = 0.0


def get(url):
    global _last
    for attempt in range(4):
        wait = 0.5 - (time.time() - _last)
        if wait > 0:
            time.sleep(wait)
        _last = time.time()
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=60) as r:
                return r.read().decode("utf-8", "replace")
        except Exception as e:
            if attempt == 3:
                raise
            print(f"  ! {e} — nouvel essai", file=sys.stderr)
            time.sleep(2 ** (attempt + 1))


ITEM_RE = re.compile(r'<article\s+class="product-miniature[^"]*"\s+data-id-product="(\d+)"(.*?)</article>', re.S)


def txt(s):
    return html.unescape(re.sub(r"<[^>]+>|\s+", " ", s)).strip()


def nettoie(nom):
    """« Santon de Provence Le bœuf de la Nativité - Collection 7cm » -> « Le bœuf de la Nativité » ;
    renvoie aussi l'année de « Nouveauté 2025 »."""
    an = re.search(r"Nouveaut[ée]\s*(\d{4})", nom)
    n = re.sub(r"^(Santon de Provence|Santon|(Accessoire|Miniature) pour [Ss]antons? de Provence)\s*[.:-]?\s*", "", nom)
    n = re.sub(r"\s*pour [Ss]antons? de Provence", "", n)
    n = re.sub(r"[\s.,–-]*Nouveaut[ée](\s*\d{4})?\.?", "", n, flags=re.I)
    n = re.sub(r"[\s.,–-]*(Accessoire\s+)?collection[\s–-]*7\s*c?m?[.\s]*", " ", n, flags=re.I)
    n = re.sub(r"\s*Accessoire( pour [Ss]antons?)?\s*$", "", n)
    n = re.sub(r"\.{2,}", "", n)
    n = re.sub(r"\s+", " ", n).strip(" .–-")
    return (n[:1].upper() + n[1:]) if n else nom, (int(an.group(1)) if an else None)


def parse(page):
    out = []
    for pid, block in ITEM_RE.findall(page):
        link = re.search(r'class="h3 product-title">\s*<a href="([^"]+)">(.*?)</a>', block, re.S)
        img = re.search(r'data-full-size-image-url="([^"]+)"', block)
        ref = re.search(r'class="product-reference text-muted">(.*?)</div>', block, re.S)
        price = re.search(r'class="product-price" content="([\d.]+)"', block)
        if not link:
            continue
        nom, an = nettoie(txt(link.group(2)))
        out.append({
            "id": ID_OFFSET + int(pid),
            "name": nom,
            "titre_site": txt(link.group(2)),
            "annee": an,
            "ref": txt(ref.group(1)) if ref else None,
            "price": float(price.group(1)) if price else None,
            "img": img.group(1) if img else None,
            "url": link.group(1),
        })
    return out


def main():
    items = {}
    for cat, typ, label in RUBRIQUES:
        n, avant = 0, None
        for p in range(1, 40):
            found = parse(get(f"{BASE}{cat}-x?page={p}"))
            ids = [f["id"] for f in found]
            if not found or ids == avant:  # au-delà de la dernière page, le site renvoie la dernière
                break
            avant = ids
            for f in found:
                if f["id"] not in items:  # un modèle rangé dans plusieurs rubriques garde la première
                    t, g = typ, label
                    if re.search(r"\b(Arbre|Sapin|Buisson)", f["name"]):
                        t, g = "decor", "Arbres et buissons"
                    elif typ == "decor":
                        g = "Bâtiments" if g in ("Étables", "Mas provençaux", "Crèches") else "Accessoires"
                    items[f["id"]] = {**f, "type": t, "groupe": g}
                    n += 1
        print(f"{label:<26} {n:>4} modèles")
    # même nom pour plusieurs modèles (onze « Etable ») : on ajoute la référence du site
    noms = {}
    for it in items.values():
        noms.setdefault(it["name"], []).append(it)
    for nom, lot in noms.items():
        if len(lot) > 1:
            refs = [it.get("ref") or "" for it in lot]
            for k, it in enumerate(lot):
                r = refs[k]
                if r and refs.count(r) == 1:  # « Etable 05 » plutôt que « Etable (Etable 05) »
                    it["name"] = r if r.lower().startswith(nom.lower()[:5]) else f"{nom} ({r})"
                else:
                    it["name"] = f"{nom} n°{k + 1}"
    data = {"source": BASE, "scrapedAt": time.strftime("%Y-%m-%d"),
            "items": sorted(items.values(), key=lambda i: i["id"])}
    OUT.write_text(json.dumps(data, ensure_ascii=False, indent=1))
    print(f"{len(items)} modèles Gonzague écrits dans {OUT}")


if __name__ == "__main__":
    main()
