from src.astre import AstreFixe
from src.chargeur_csv import charger_csv, charger_projectile_csv
from src.projectile import Projectile
from src.physique import calculer_trajectoire, calcule_trajectoire_entre_astres
from src.exceptions import *


class Simulation:
    """Contient la liste des astres et projectiles, et génère leurs trajectoires via physique_Kepler"""
    def __init__(self):
        self.astres: list[AstreFixe] = []
        self.projectiles: list[Projectile] = []
        self.astres_active = []
        self.dt = 0.1

    @property
    def astres_et_projectiles(self):
        return self.astres, self.projectiles

    def temps_max(self, padt=50):
        """
        :param padt: Ajoute un peu de temps après la disparition du dernier projectile.
        :return: Le temps maximal de la ligne du temps
        """
        t_max = 0
        if self.projectiles:
            for projectile in self.projectiles:
                temps_mort = projectile.temps_apparition + len(projectile.historique)
                if temps_mort > t_max:
                    t_max = temps_mort
        return t_max + padt

    def calculer(self, t):
        #prendre en compte le temps apparition!!!
        
        #astre_active = []
        #for astre in self.astres: # TODO a changer pour prendre moins de temps
        #    if astre.actif:
        #        astre_active.append(astre)
        
        
        for projectile in self.projectiles:
            if projectile.actif:
            #    projectile.reinitialiser()  # Efface l'ancien historique avant de recalculer
                try:
                    calculer_trajectoire(projectile, self.astres, t, self.dt,
                                                            int(projectile.temps_apparition + projectile.duree_vie))
                    if projectile.cible is not None:
                        projectile.etat = "collision"
                except TempsMaximumAtteinte:
                    projectile.etat = "expire"
                except HorsSystemeError:
                    print(f"Le projectile {projectile.nom} est sorti du système!"
                          f"Portez attention aux valeurs de vit0_x et vit0_y, elles sont en UA/jour.")
                    projectile.etat = "hors systeme"

    def trouve_projectile_entre_astre(self, projectile:Projectile, astre_debut:AstreFixe, astre_cible:AstreFixe, temps_de_vole:int):
        try:
            return calcule_trajectoire_entre_astres(projectile, astre_debut, astre_cible, temps_de_vole, self.astres)
        except TempsMaximumAtteinte, HorsSystemeError:
            raise ValueError("Hors du systeme ou temps Maximum atteinte.")
            
    def reinitialiser(self):
        """  _Renitialise tout l'historique des projectiles_
        """
        for projectile in self.projectiles:
            projectile.reinitialiser()
        print('etat->reset :', self.projectiles[-1].historique[0])
        
    def importer(self, fichier):
        astres, projectiles = charger_csv(fichier)
        self.astres = astres.copy()
        self.projectiles = projectiles.copy()

    def importer_projectile(self, chemin:str):
        projectiles = charger_projectile_csv(chemin)
        noms = [projectile.nom for projectile in self.projectiles]
        for projectile in projectiles:
            if projectile.nom in noms:
                raise ValueError(f"Il y a deja un projecile existant avec le nom \"{projectile.nom}\" dans la simulation.")
            self.projectiles.append(projectile)