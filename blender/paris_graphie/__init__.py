"""Paris-graphie pour Blender (Bouchaud Architectes) : contexte bâti autour d'une adresse de Paris ou de la Métropole du Grand Paris.

Panneau : vue 3D, barre latérale (touche N), onglet Paris-graphie. Les données sont lues par donnees.py (dans un fil à part, l'interface reste
utilisable), puis scene.py crée les objets par petits lots.
Données ouvertes : Apur (ODbL), IGN et DGFiP (Licence Ouverte), CSTB, Base Adresse Nationale. Contact : h.bokobza@bouchaudarchitectes.com
"""
import json, os, tempfile, threading, time
import bpy
from bpy.app.handlers import persistent
from . import donnees, scene

class Travail:
    """Un import en cours. Le fil de lecture ne touche qu'à cet objet, jamais à l'opérateur ni à la scène, que Blender peut libérer avant qu'il ait fini."""
    def __init__(self, cache, args): self.cache, self.args = cache, args; self.annuler = False; self.msg, self.part = 'Préparation', 0.0; self.ctx = self.erreur = None
    def suivi(self, m, p): self.msg, self.part = m, p * .8
    def lire(self):
        try: self.ctx = donnees.contexte(reseau=donnees.Reseau(self.cache, self.suivi, lambda: self.annuler), **self.args)
        except donnees.Annule: pass
        except donnees.Erreur as e: self.erreur = str(e)
        except Exception as e:
            import traceback; traceback.print_exc()
            self.erreur = 'Erreur inattendue (%s : %s). Détail dans la console ; merci de le signaler à h.bokobza@bouchaudarchitectes.com.' % (type(e).__name__, e)

ACTIF = [None]          # le Travail en cours (un seul à la fois), lu par le panneau
HORS_LIGNE = 'Accès au réseau désactivé dans Blender : cochez « Allow Online Access » (Autoriser l\'accès en ligne) dans Préférences > Système > Réseau.'


def dossier_cache():
    try: return bpy.utils.extension_path_user(__package__, path='cache', create=True)
    except Exception: return os.path.join(tempfile.gettempdir(), 'paris-graphie-blender')

class PGReglages(bpy.types.PropertyGroup):
    adresse: bpy.props.StringProperty(name='Adresse', description='Adresse à Paris ou dans la Métropole du Grand Paris, avec la commune. Exemple : 24 rue de Paris, Montreuil')
    rayon: bpy.props.IntProperty(name='Rayon', description='Rayon autour de l\'adresse, en mètres. Un bâtiment touché par le cercle est importé entier', default=150, min=donnees.RAYON_MIN, max=donnees.RAYON_MAX, step=10)
    batiments: bpy.props.BoolProperty(name='Bâtiments', description='Emprises de l\'Apur extrudées à la hauteur médiane, avec leurs indicateurs', default=True)
    parcelles: bpy.props.BoolProperty(name='Parcelles', description='Contours du cadastre, posés sur le terrain', default=True)
    terrain: bpy.props.BoolProperty(name='Terrain', description='Relief de l\'IGN (RGE ALTI)', default=True)
    garder: bpy.props.BoolProperty(name='Garder l\'origine de la scène', description='Aligne cet import sur les précédents. Décoché : l\'adresse devient l\'origine, et les imports précédents ne sont plus alignés avec elle', default=True)
    bilan: bpy.props.StringProperty(options={'HIDDEN'})
    echec: bpy.props.BoolProperty(options={'HIDDEN'})


class PG_OT_importer(bpy.types.Operator):
    """Importer le contexte bâti autour de l'adresse"""
    bl_idname = 'paris_graphie.importer'; bl_label = 'Importer le contexte'; bl_options = {'UNDO'}

    @classmethod
    def poll(cls, context):
        if ACTIF[0]: cls.poll_message_set('Un import est déjà en cours'); return False
        if context.mode != 'OBJECT': cls.poll_message_set('Passez en mode Objet'); return False
        return True

    def preparer(self, context):
        r = context.scene.paris_graphie; r.bilan = ''; r.echec = False
        if not bpy.app.online_access: return self.echec(context, HORS_LIGNE)
        if not r.adresse.strip(): return self.echec(context, 'Saisissez une adresse, par exemple : 3 rue Duroc, Paris.')
        if not (r.batiments or r.parcelles or r.terrain): return self.echec(context, 'Cochez au moins un élément à importer.')
        self.scene_nom = context.scene.name
        self.T = ACTIF[0] = Travail(dossier_cache(), dict(adresse=r.adresse, rayon=r.rayon, origine=scene.origine(context.scene) if r.garder else None, batiments=r.batiments, cadastre=r.parcelles, terrain=r.terrain))
        return True

    def echec(self, context, msg):
        r = context.scene.paris_graphie; r.bilan = msg; r.echec = True; self.report({'ERROR'}, msg); return False

    def terminer(self, context, C):
        x = self.T.ctx; sc = C.scene; r = sc.paris_graphie; W = x['avertissements'] + C.finir(); rempl = scene.remplacer(sc, C.racine)
        context.view_layer.update()         # sans quoi la sélection contient encore les objets retirés
        for o in list(context.view_layer.objects.selected): o.select_set(False)
        if C.cible and context.scene == sc: C.cible.select_set(True); context.view_layer.objects.active = C.cible
        n = [(len(x['batiments']), 'bâtiment'), (len(x['parcelles']), 'parcelle')]
        r.bilan = '\n'.join(['%s : %s%s%s.' % (x['adresse'], ', '.join('%d %s%s' % (k, t, 's' if k > 1 else '') for k, t in n if k) or 'aucun bâtiment ni parcelle',
                                               ', terrain' if x['terrain'] else '', ' ; import précédent remplacé' if rempl else '')] + W)
        self.report({'WARNING'} if W else {'INFO'}, r.bilan.replace('\n', ' '))

    # ---- appel direct (script, ligne de commande) : tout d'un coup
    def execute(self, context):
        if not self.preparer(context): return {'CANCELLED'}
        try:
            self.T.lire()
            if self.T.erreur: self.echec(context, self.T.erreur); return {'CANCELLED'}
            C = scene.Construction(context.scene, self.T.ctx)
            try:
                for _ in C: pass
            except Exception: C.defaire(); raise
            self.terminer(context, C); return {'FINISHED'}
        finally: ACTIF[0] = None

    # ---- depuis le panneau : lecture dans un fil, création des objets par lots de 40 ms
    def invoke(self, context, event):
        if bpy.app.background: return self.execute(context)
        if not self.preparer(context): return {'CANCELLED'}
        self.C = self.it = None; self.fait = 0; self.fil = threading.Thread(target=self.T.lire, daemon=True); self.fil.start()
        wm = context.window_manager; self.horloge = wm.event_timer_add(.1, window=context.window); wm.modal_handler_add(self); return {'RUNNING_MODAL'}

    def modal(self, context, event):
        for w in context.window_manager.windows:
            for a in w.screen.areas:
                if a.type == 'VIEW_3D': a.tag_redraw()
        if event.type == 'ESC' and event.value == 'PRESS': self.T.annuler = True
        if event.type != 'TIMER': return {'RUNNING_MODAL'} if self.C or event.type == 'ESC' else {'PASS_THROUGH'}       # pendant la création, rien ne doit modifier la scène
        if self.T.annuler: return self.arreter(context, 'Import annulé.', False)       # le fil s'arrête de lui-même à sa prochaine lecture
        if self.fil.is_alive(): return {'PASS_THROUGH'}
        if self.T.erreur: return self.arreter(context, self.T.erreur, True)
        if self.C is None:
            sc = bpy.data.scenes.get(self.scene_nom)
            if sc is None: return self.arreter(context, 'La scène de départ n\'existe plus.', True)
            if context.mode != 'OBJECT': self.T.msg = 'En attente du mode Objet'; return {'PASS_THROUGH'}
            self.C = scene.Construction(sc, self.T.ctx); self.it = iter(self.C)
        t = time.monotonic()
        try:
            while time.monotonic() - t < .04:
                next(self.it); self.fait += 1
            self.T.msg = 'Création des objets (%d/%d)' % (self.fait, self.C.total); self.T.part = .8 + .2 * self.fait / max(1, self.C.total)
        except StopIteration:
            C = self.C; self.fin(context); self.terminer(context, C); cadrer(context); return {'FINISHED'}
        except Exception as e:
            import traceback; traceback.print_exc(); return self.arreter(context, 'Création des objets interrompue (%s).' % e, True)
        return {'RUNNING_MODAL'}

    def fin(self, context):
        if self.horloge: context.window_manager.event_timer_remove(self.horloge); self.horloge = None
        self.C = self.it = None; ACTIF[0] = None
    def arreter(self, context, msg, echec):
        if self.C: self.C.defaire()
        self.fin(context)
        if echec: self.echec(context, msg)
        else: context.scene.paris_graphie.bilan = msg; self.report({'INFO'}, msg)
        return {'CANCELLED'}
    def cancel(self, context): self.T.annuler = True; self.fin(context)          # fermeture du fichier ou de Blender pendant l'import


class PG_OT_annuler(bpy.types.Operator):
    """Arrêter l'import en cours (Échap)"""
    bl_idname = 'paris_graphie.annuler'; bl_label = 'Annuler'
    def execute(self, context):
        if ACTIF[0]: ACTIF[0].annuler = True
        return {'FINISHED'}


def cadrer(context):
    """Cadre la vue 3D sur l'import (le bâtiment de l'adresse au centre) et recule la limite d'affichage."""
    r = context.scene.paris_graphie
    for a in context.window.screen.areas:
        if a.type != 'VIEW_3D': continue
        s = a.spaces.active; s.clip_end = max(s.clip_end, 10000); o = context.view_layer.objects.active; v = s.region_3d
        if v and o and o.select_get(): v.view_location = o.matrix_world.translation; v.view_distance = max(100, r.rayon * 2.2)
        if v and v.view_perspective == 'CAMERA': v.view_perspective = 'PERSP'


# ------------------------------------------------------------------ panneaux
def lignes(col, context, texte, icone='NONE'):
    """Texte sur plusieurs lignes, coupé à la largeur du panneau (Blender ne le fait pas)."""
    n = max(20, int(context.region.width / (7 * context.preferences.system.ui_scale)) - 4)
    for para in texte.split('\n'):
        l = ''
        for m in para.split(' '):
            if l and len(l) + 1 + len(m) > n: col.label(text=l, icon=icone); icone = 'BLANK1' if icone != 'NONE' else icone; l = m
            else: l = (l + ' ' + m).strip()
        col.label(text=l, icon=icone); icone = 'BLANK1' if icone != 'NONE' else icone

class Panneau: bl_space_type = 'VIEW_3D'; bl_region_type = 'UI'; bl_category = 'Paris-graphie'

class PG_PT_import(Panneau, bpy.types.Panel):
    bl_label = 'Contexte d\'une adresse'
    def draw(self, context):
        l = self.layout; r = context.scene.paris_graphie; c = l.column(); T = ACTIF[0]; c.enabled = T is None
        c.label(text='Adresse (Paris ou Grand Paris)'); c.prop(r, 'adresse', text='', icon='HOME'); c.prop(r, 'rayon', text='Rayon (m)')
        g = c.column(align=True); g.prop(r, 'batiments'); g.prop(r, 'parcelles'); g.prop(r, 'terrain')
        if scene.origine(context.scene): c.prop(r, 'garder')
        if T:
            l.progress(factor=T.part, text='%d %%' % round(T.part * 100)); lignes(l.column(align=True), context, T.msg); l.operator('paris_graphie.annuler', icon='X')
        else:
            b = l.row(); b.scale_y = 1.4; b.operator('paris_graphie.importer', icon='IMPORT')
            if not bpy.app.online_access: lignes(l.column(align=True), context, HORS_LIGNE, 'ERROR')
            elif r.bilan: lignes(l.column(align=True), context, r.bilan, 'ERROR' if r.echec else 'INFO')

class PG_PT_batiment(Panneau, bpy.types.Panel):
    bl_label = 'Bâtiment sélectionné'
    @classmethod
    def poll(cls, context): return context.object is not None and context.object.get('pg_type') == 'batiment'
    def draw(self, context):
        o = context.object; c = self.layout.column(align=True); Q = json.loads(o.get('pg_sources', '{}'))
        for k, (lib, u) in donnees.CHAMPS.items():
            if k not in o or k in ('annee_approchee', 'lien') or k == 'adresse' and 'adresses' in o: continue
            v = o[k]; t = ('%.1f' % v).replace('.', ',') if isinstance(v, float) else str(v)
            if k == 'annee_construction' and o.get('annee_approchee'): t = 'vers ' + t
            if k == 'niveaux' and 'Estimation' in Q.get(k, ''): t += ' (estimé)'
            lignes(c, context, '%s : %s%s' % (lib, t, ' ' + u if u else ''))
        if not o.get('pg_hauteur_connue', True): lignes(c, context, 'Hauteur inconnue : emprise au sol seulement.', 'ERROR')
        lignes(c, context, 'Source de chaque valeur : infobulle, dans Propriétés de l\'objet > Propriétés personnalisées.')
        if 'lien' in o: self.layout.operator('wm.url_open', text='Fiche complète', icon='URL').url = o['lien']

class PG_PT_origine(Panneau, bpy.types.Panel):
    bl_label = 'Origine et sources'; bl_options = {'DEFAULT_CLOSED'}
    def draw(self, context):
        c = self.layout.column(align=True); o = scene.origine(context.scene)
        if o: lignes(c, context, 'Point (0,0,0) de la scène, en Lambert 93 :\nE %.2f m\nN %.2f m\nZ %.2f m NGF\nLe nord de la grille est vers +Y.' % o)
        else: lignes(c, context, 'L\'origine sera l\'adresse, arrondie au mètre.')
        c.separator(); lignes(c, context, 'Données ouvertes : Apur (ODbL), IGN et DGFiP (Licence Ouverte), CSTB (BDNB), Base Adresse Nationale. Volumes simplifiés : un contexte d\'esquisse, pas un relevé.')
        c.operator('wm.url_open', text='Paris-graphie', icon='URL').url = donnees.SITE


CLASSES = (PGReglages, PG_OT_importer, PG_OT_annuler, PG_PT_import, PG_PT_batiment, PG_PT_origine)

def arret():
    if ACTIF[0]: ACTIF[0].annuler = True
    ACTIF[0] = None

@persistent
def ouverture(*_): arret()

def register():
    for c in CLASSES: bpy.utils.register_class(c)
    bpy.types.Scene.paris_graphie = bpy.props.PointerProperty(type=PGReglages); bpy.app.handlers.load_post.append(ouverture)

def unregister():
    arret(); bpy.app.handlers.load_post.remove(ouverture); del bpy.types.Scene.paris_graphie
    for c in reversed(CLASSES): bpy.utils.unregister_class(c)
