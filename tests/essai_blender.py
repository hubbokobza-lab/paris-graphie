"""Essai de l'add-on dans un vrai Blender, avec le réseau (à la main, pas dans les tests GitHub). L'add-on doit être installé et activé :

    Blender --background --factory-startup --online-mode --python-exit-code 1 --python tests/essai_blender.py -- "3 rue Duroc, Paris" 150 [sortie.blend]
"""
import json, sys, time
import bpy, bmesh
import addon_utils
MOD = next(m.__name__ for m in addon_utils.modules() if m.__name__.endswith('paris_graphie')); addon_utils.enable(MOD)
D = sys.modules[MOD + '.donnees']; a = sys.argv[sys.argv.index('--') + 1:]; S = bpy.context.scene; R = S.paris_graphie; R.adresse = a[0]; R.rayon = int(a[1])
t = time.time(); assert bpy.ops.paris_graphie.importer() == {'FINISHED'}, R.bilan; t = time.time() - t
O = [o for o in S.objects if o.get('pg_type')]; B = [o for o in O if o['pg_type'] == 'batiment']; ko = []
def verifie(c, m):
    if not c: ko.append(m)
ouverts = faux = 0; pire = 0
for o in B:
    m = bmesh.new(); m.from_mesh(o.data); h = o.get('hauteur_mediane_m', 0)
    if h:
        ouverts += any(not e.is_manifold for e in m.edges); v = m.calc_volume(signed=True); e = abs(v / h / o['emprise_au_sol_m2'] - 1); faux += v <= 0
        if o['emprise_au_sol_m2'] > 50: pire = max(pire, e)
        verifie(abs(o.dimensions.z - h) < .001, 'hauteur de ' + o.name)
    m.free(); Q = json.loads(o['pg_sources'])
    verifie(all(k in Q for k in D.CHAMPS if k in o), 'source manquante : ' + o.name)
verifie(not ouverts, '%d volumes ouverts' % ouverts); verifie(not faux, '%d volumes retournés' % faux); verifie(pire < .04, 'écart d\'emprise %.1f %%' % (100 * pire))
verifie(S.unit_settings.system == 'METRIC' and S.unit_settings.scale_length == 1, 'unités')
x, y, z = (S[k] for k in ('pg_origine_l93_x', 'pg_origine_l93_y', 'pg_origine_z_ngf')); c = bpy.context.view_layer.objects.active
print('BILAN', R.bilan.replace('\n', ' | ')); print('%d objets en %.1f s ; origine L93 %.0f %.0f %.0f ; écart d\'emprise maximal %.2f %%' % (len(O), t, x, y, z, 100 * pire))
if c and c.get('pg_a_l_adresse'):
    print('ADRESSE', c.name, tuple(round(v, 1) for v in c.location), {k: c[k] for k in D.CHAMPS if k in c})
    loc = [(x + (c.matrix_world @ v.co).x, y + (c.matrix_world @ v.co).y) for v in c.data.vertices[:1]][0]; print('  premier sommet, longitude et latitude :', D.wgs(*loc))
# calage : un point sûrement dans le bâtiment tombe dans la parcelle que lui donne la carte (contour lu à une autre source, le cadastre de l'IGN)
Z = {o["identifiant"]: [o.data.vertices[e.vertices[0]].co[:2] for e in o.data.edges] for o in O if o["pg_type"] == "parcelle" and "identifiant" in o}; bon = tot = 0
for o in B:
    if o.get("parcelle") in Z and o["emprise_au_sol_m2"] > 30:
        lo, la = map(float, o["lien"].split("=")[1].split(",")); p = D.l93(lo, la); tot += 1; bon += D.inside((p[0] - x, p[1] - y), Z[o["parcelle"]])
print("calage sur le cadastre : %d bâtiments sur %d dans leur parcelle" % (bon, tot)); verifie(bon >= .95 * tot - 1, "calage sur le cadastre")          # quelques emprises sont à cheval sur deux parcelles
# un second import de la même adresse remplace le premier et laisse les objets de l'utilisateur
n = len(S.objects); cube = bpy.data.objects.new('à moi', None); next(k for k in S.collection.children_recursive if k.name.startswith('Bâtiments')).objects.link(cube)
assert bpy.ops.paris_graphie.importer() == {'FINISHED'}; verifie(len(S.objects) == n + 1 and cube.name in S.objects, 'remplacement : %d objets, %d attendus' % (len(S.objects), n + 1))
# erreurs : message clair, rien de créé
for adr in ('zzzqqxx', '10 rue de la République, Lyon', ''):
    R.adresse = adr; m = len(S.objects)
    try: r = bpy.ops.paris_graphie.importer()
    except RuntimeError: r = {'CANCELLED'}
    verifie(r == {'CANCELLED'} and R.echec and len(S.objects) == m, 'erreur attendue pour ' + repr(adr)); print('  refus :', R.bilan)
R.adresse = a[0]
if len(a) > 2: bpy.ops.wm.save_as_mainfile(filepath=a[2])
print('ÉCHEC : ' + ' ; '.join(ko[:8]) if ko else 'TOUT EST BON'); sys.exit(1 if ko else 0)
