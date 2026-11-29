"""Polices et logo de la fiche PDF (à relancer seulement si on change de police ou de logo).
Produit static/pdf-fonts.json : trois graisses d'Inter (licence SIL OFL), réduites aux caractères
de l'encodage WinAnsi, avec leurs chasses, pour être incorporées telles quelles dans le PDF.
Le logo (static/pdf-logo.jpg, blanc sur le bleu nuit de la couverture) est rendu à part depuis
static/logo-bouchaud-source.svg (voir tests ou le script de mise en page).
Usage : python pipeline/pdf_assets.py [dossier des polices Inter .otf]"""
import base64, io, json, os, sys
from fontTools.ttLib import TTFont
from fontTools import subset

SRC = sys.argv[1] if len(sys.argv) > 1 else '/usr/share/fonts/opentype/inter'
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'static', 'pdf-fonts.json')
FACES = {'L': 'InterDisplay-Light.otf', 'R': 'Inter-Regular.otf', 'B': 'Inter-SemiBold.otf'}

def winansi(code):
    try: return bytes([code]).decode('cp1252')
    except UnicodeDecodeError: return None

RENAME = {'two.sups': 'twosuperior', 'three.sups': 'threesuperior', 'one.sups': 'onesuperior', 'uni00B5': 'mu'}

def rename(f):
    """Noms de glyphes standard (twosuperior, mu…) : les lecteurs PDF retrouvent les caractères d'une police
    simple par le nom du glyphe ; sans eux, « m² » s'affiche avec un carré vide."""
    import re
    buf = io.StringIO(); f.saveXML(buf); x = buf.getvalue()
    for a, b in RENAME.items():
        x = re.sub(r'(?<=["\s=])' + re.escape(a) + r'(?=["\s,])', b, x)
    g = TTFont(); g.importXML(io.StringIO(x)); out = io.BytesIO(); g.save(out); out.seek(0)
    return TTFont(out)

def build(path):
    f = TTFont(path)
    chars = {c: winansi(c) for c in range(32, 256)}
    uni = sorted({ord(ch) for ch in chars.values() if ch} | {0x2019, 0x2026, 0x2013, 0x2014, 0x00A0, 0x202F, 0x2192, 0x2197, 0x00B7})
    opt = subset.Options(); opt.layout_features = ['kern', 'liga']; opt.name_IDs = ['*']; opt.notdef_outline = True; opt.desubroutinize = True
    s = subset.Subsetter(opt); s.populate(unicodes=uni); s.subset(f)
    f = rename(f)
    cmap = f.getBestCmap(); hmtx = f['hmtx'].metrics; upm = f['head'].unitsPerEm
    W = []
    for c in range(32, 256):
        ch = chars[c]; g = cmap.get(ord(ch)) if ch else None
        W.append(round(hmtx[g][0] * 1000 / upm) if g else 0)
    hh = f['hhea']; os2 = f['OS/2']; hd = f['head']
    buf = io.BytesIO(); f.save(buf)
    return {'name': f['name'].getDebugName(6).replace(' ', ''), 'w': W,
            'asc': round(hh.ascent * 1000 / upm), 'desc': round(hh.descent * 1000 / upm),
            'cap': round(getattr(os2, 'sCapHeight', 700) * 1000 / upm),
            'bbox': [round(v * 1000 / upm) for v in (hd.xMin, hd.yMin, hd.xMax, hd.yMax)],
            'data': base64.b64encode(buf.getvalue()).decode()}

if __name__ == '__main__':
    out = {k: build(os.path.join(SRC, v)) for k, v in FACES.items()}
    json.dump(out, open(OUT, 'w'), separators=(',', ':'))
    print('pdf-fonts.json :', {k: len(v['data']) * 3 // 4 for k, v in out.items()}, 'octets')
