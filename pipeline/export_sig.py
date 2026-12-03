"""Export pour les logiciels de cartographie (QGIS, ArcGIS, GeoPandas) : un GeoPackage par carte.

  python pipeline/export_sig.py <dossier de la carte publiée> <fichier.gpkg>
  PG_CARTE=93 python pipeline/export_sig.py ../site_neuf/93 paris-graphie-93.gpkg

Une couche « immeubles » : le contour de chaque bâtiment (WGS84, EPSG:4326) et les colonnes de l'export complet
api/immeubles.csv.gz (mêmes libellés que la carte). Les bâtiments absents de cet export (sans adresse et hors des parcelles
adressées) gardent leur contour, avec leur seul rang. Les colonnes entièrement numériques sont typées en nombres.
Le fichier s'ouvre dans QGIS par glisser-déposer. Écrit avec la bibliothèque standard (sqlite3) : aucune dépendance de plus.
"""
import csv, gzip, io, os, re, sqlite3, struct, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from core import State, build_poly, LON0, LAT0, Q
import territoire as T

WGS84 = ('GEOGCS["WGS 84",DATUM["WGS_1984",SPHEROID["WGS 84",6378137,298.257223563,AUTHORITY["EPSG","7030"]],AUTHORITY["EPSG","6326"]],'
         'PRIMEM["Greenwich",0,AUTHORITY["EPSG","8901"]],UNIT["degree",0.0174532925199433,AUTHORITY["EPSG","9122"]],AUTHORITY["EPSG","4326"]]')


def contours(st):
    """Contour de chaque bâtiment en longitude et latitude (MultiPolygon shapely), dans l'ordre des rangs."""
    import shapely
    from shapely.geometry import MultiPolygon, Polygon
    nr, rl, ab, dl = st.s('nr'), st.s('rl'), st.s('ab'), st.s('dl')
    out = []; ri = 0; dp = 0
    for s in range(st.N):
        rings = []
        for _ in range(int(nr[s])):
            L = int(rl[ri]); x0, y0 = int(ab[2 * ri]), int(ab[2 * ri + 1])
            seg = dl[dp:dp + 2 * (L - 1)].astype(np.int64).reshape(-1, 2)
            pts = np.vstack([[0, 0], np.cumsum(seg, axis=0)]) + [x0, y0]
            dp += 2 * (L - 1); ri += 1
            rings.append(np.c_[np.round(LON0 + pts[:, 0] * Q, 7), np.round(LAT0 + pts[:, 1] * Q, 7)])
        g = build_poly(rings) if rings and len(rings[0]) >= 3 else Polygon()
        if not g.is_valid: g = shapely.make_valid(g)
        if g.geom_type == 'Polygon': g = MultiPolygon([g])
        elif g.geom_type != 'MultiPolygon': g = MultiPolygon([p for p in getattr(g, 'geoms', []) if p.geom_type == 'Polygon'])
        out.append(g)
    return out


def nombre(v):
    """Valeur numérique d'une cellule de l'export (« 19,8 », « 1 830 »), ou None."""
    try: x = float(re.sub(r'[\s  ]', '', v).replace(',', '.'))
    except ValueError: return None
    return int(x) if x == int(x) and abs(x) < 2 ** 53 and '.' not in v and ',' not in v else x


def attributs(site):
    """Colonnes et lignes de api/immeubles.csv.gz, par rang de bâtiment ; colonnes numériques converties."""
    p = os.path.join(site, 'api', 'immeubles.csv.gz')
    if not os.path.exists(p): return [], {}, {}
    r = csv.reader(io.TextIOWrapper(gzip.open(p), encoding='utf-8', newline='')); cols = next(r)[1:]; L = {}
    for row in r: L[int(row[0])] = row[1:]
    typ = {}
    for j, c in enumerate(cols):
        vals = [l[j] for l in L.values() if j < len(l) and l[j] != '']
        if vals and c not in ('SIREN du propriétaire', 'Parcelle cadastrale') and all(nombre(v) is not None for v in vals):
            typ[j] = 'INTEGER' if all(isinstance(nombre(v), int) for v in vals) else 'REAL'
    return cols, L, typ


def blob(g, srid=4326):
    """Géométrie au format GeoPackage : en-tête « GP », emprise, puis WKB."""
    x0, y0, x1, y1 = g.bounds
    return b'GP\x00\x03' + struct.pack('<i', srid) + struct.pack('<4d', x0, x1, y0, y1) + g.wkb


def ecrire(site, out):
    st = State(site); G = contours(st); cols, L, typ = attributs(site)
    if os.path.exists(out): os.remove(out)
    db = sqlite3.connect(out); c = db.cursor()
    c.execute('PRAGMA application_id = 1196444487'); c.execute('PRAGMA user_version = 10300')      # « GPKG », version 1.3
    c.executescript('''
    CREATE TABLE gpkg_spatial_ref_sys (srs_name TEXT NOT NULL, srs_id INTEGER NOT NULL PRIMARY KEY, organization TEXT NOT NULL, organization_coordsys_id INTEGER NOT NULL, definition TEXT NOT NULL, description TEXT);
    CREATE TABLE gpkg_contents (table_name TEXT NOT NULL PRIMARY KEY, data_type TEXT NOT NULL, identifier TEXT UNIQUE, description TEXT DEFAULT '', last_change DATETIME NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')), min_x DOUBLE, min_y DOUBLE, max_x DOUBLE, max_y DOUBLE, srs_id INTEGER, CONSTRAINT fk_gc_r_srs_id FOREIGN KEY (srs_id) REFERENCES gpkg_spatial_ref_sys(srs_id));
    CREATE TABLE gpkg_geometry_columns (table_name TEXT NOT NULL, column_name TEXT NOT NULL, geometry_type_name TEXT NOT NULL, srs_id INTEGER NOT NULL, z TINYINT NOT NULL, m TINYINT NOT NULL, CONSTRAINT pk_geom_cols PRIMARY KEY (table_name, column_name), CONSTRAINT fk_gc_tn FOREIGN KEY (table_name) REFERENCES gpkg_contents(table_name), CONSTRAINT fk_gc_srs FOREIGN KEY (srs_id) REFERENCES gpkg_spatial_ref_sys (srs_id));
    ''')
    c.executemany('INSERT INTO gpkg_spatial_ref_sys VALUES (?,?,?,?,?,?)', [
        ('WGS 84 geodetic', 4326, 'EPSG', 4326, WGS84, 'longitude, latitude en degrés'),
        ('Undefined cartesian SRS', -1, 'NONE', -1, 'undefined', 'repère cartésien non défini'),
        ('Undefined geographic SRS', 0, 'NONE', 0, 'undefined', 'repère géographique non défini')])
    q = lambda n: '"%s"' % n.replace('"', '""')
    c.execute('CREATE TABLE immeubles (fid INTEGER PRIMARY KEY AUTOINCREMENT NOT NULL, geom MULTIPOLYGON, batiment INTEGER NOT NULL, %s)'
              % ', '.join('%s %s' % (q(n), typ.get(j, 'TEXT')) for j, n in enumerate(cols)) if cols else
              'CREATE TABLE immeubles (fid INTEGER PRIMARY KEY AUTOINCREMENT NOT NULL, geom MULTIPOLYGON, batiment INTEGER NOT NULL)')
    ins = 'INSERT INTO immeubles (geom, batiment%s) VALUES (?, ?%s)' % (''.join(', ' + q(n) for n in cols), ', ?' * len(cols))
    def lignes():
        for s, g in enumerate(G):
            if g.is_empty: continue
            l = L.get(s) or [''] * len(cols); l = l + [''] * (len(cols) - len(l))
            yield [blob(g), s] + [(None if v == '' else nombre(v) if j in typ else v) for j, v in enumerate(l)]
    c.executemany(ins, lignes())
    B = np.array([g.bounds for g in G if not g.is_empty])
    maj = st.H.get('maj') or time.strftime('%Y-%m-%d')
    c.execute('INSERT INTO gpkg_contents (table_name, data_type, identifier, description, min_x, min_y, max_x, max_y, srs_id) VALUES (?,?,?,?,?,?,?,?,?)',
              ('immeubles', 'features', 'Paris-graphie : immeubles (%s)' % T.NOM,
               'Bouchaud Architectes, données ouvertes (Apur, Ville de Paris, BDNB, IGN, DGFiP, Insee…), export du %s. '
               'Sources et licences : https://paris-graphie.bouchaudarchitectes.com/api/sources.json' % maj,
               float(B[:, 0].min()), float(B[:, 1].min()), float(B[:, 2].max()), float(B[:, 3].max()), 4326))
    c.execute("INSERT INTO gpkg_geometry_columns VALUES ('immeubles', 'geom', 'MULTIPOLYGON', 4326, 0, 0)")
    db.commit(); n = c.execute('SELECT count(*), count("Commune") FROM immeubles').fetchone() if cols else (c.execute('SELECT count(*) FROM immeubles').fetchone()[0], 0)
    db.execute('VACUUM'); db.close()
    print('export SIG (%s) : %d bâtiments dont %d décrits, %d colonnes, %.1f Mo' % (T.NOM, n[0], n[1], len(cols) + 1, os.path.getsize(out) / 1e6), flush=True)


if __name__ == '__main__':
    ecrire(sys.argv[1], sys.argv[2])
