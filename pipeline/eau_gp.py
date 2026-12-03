"""Cours d'eau des quatre cartes réunis dans un seul fichier (static/eau_gp.json, publié à la racine du site) :
chaque carte dessine ainsi la Seine, la Marne et les canaux au-delà de son propre territoire, d'un bout à l'autre de la Métropole.

  python pipeline/eau_gp.py <site assemblé>      # lit base.json, 92/base.json, 93/base.json, 94/base.json

Seuls les plans d'eau de plus de 20 000 m² sont repris (Seine, Marne, canaux, grands lacs), au mètre près.
Format : { "75": [polygone, …], "92": […], … } ; un polygone est une liste d'anneaux de [longitude, latitude], comme la clé « w » de base.json.
À relancer quand le fond de plan d'une carte change."""
import gzip, json, math, os, sys

KX, KY, MINI = 111320 * math.cos(math.radians(48.85)), 110574, 20000

def aire(r): return abs(sum(r[i][0] * r[i + 1][1] - r[i + 1][0] * r[i][1] for i in range(len(r) - 1))) / 2 * KX * KY

def anneau(r):
    o = []
    for x, y in r:
        p = [round(x, 5), round(y, 5)]
        if not o or o[-1] != p: o.append(p)
    return o

def main(site):
    out = {}
    for c, d in (('75', ''), ('92', '92'), ('93', '93'), ('94', '94')):
        b = open(os.path.join(site, d, 'base.json'), 'rb').read()
        if b[:2] == b'\x1f\x8b': b = gzip.decompress(b)
        out[c] = [[a for a in (anneau(r) for r in p) if len(a) > 3] for p in json.loads(b)['w'] if aire(p[0]) > MINI]
        print('carte %s : %d plans d\'eau repris' % (c, len(out[c])))
    f = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'static', 'eau_gp.json')
    s = json.dumps(out, separators=(',', ':')); open(f, 'w').write(s)
    print('static/eau_gp.json : %.0f ko' % (len(s) / 1e3))

if __name__ == '__main__':
    main(sys.argv[1])
