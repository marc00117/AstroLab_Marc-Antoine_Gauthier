import tkinter.messagebox as messagebox
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg, NavigationToolbar2Tk

from src.widgets import FOND, texte, ctk, bouton, ChoixOptionMenu
from src.astre import AstreFixe
from src.projectile import Projectile

# Import uniquement pour les annotations de type afin d'éviter une dépendance circulaire.
from typing import TYPE_CHECKING
if TYPE_CHECKING:
    from src.graphique import FenetreSimulateur


class WindowProjectileAstre(ctk.CTkToplevel):
    """
    _Fenêtre affichant l'évolution de la distance entre 
    un projectile et un astre sélectionnés par l'utilisateur._ 
    """
    def __init__(self, master):
        super().__init__(master)
        self.master: FenetreSimulateur
        
        # Vérifie que la simulation contient au moins un astre et un projectile.
        astres = self.master.simulateur.astres
        projectiles = self.master.simulateur.projectiles
        if not astres:
            messagebox.showinfo("Le formulaire a echouer!", "Il n'y a pas d'astre en se moment", parent=self)
            self.destroy()
            return
        elif not projectiles:
            messagebox.showinfo("Le formulaire a echouer!", "Il n'y a pas de projectile en se moment", parent=self)
            self.destroy()
            return
        
        # Configuration de base de la fenêtre.
        self.title(f"AstroLab : Distance de entre un projectile et un astre ")
        self.geometry("1400x800")
        self.protocol("WM_DELETE_WINDOW", self.destroy)  # NE PAS ENLEVER : ferme proprement la fenêtre
        
        self.optionProjectileAstre = OptionProjectileAstre(self)
        projectile, astre = self.optionProjectileAstre.choix()
        self.graphiqueProjectileAstre = GraphiqueProjectileAstre(self, projectile, astre)
    
        self.optionProjectileAstre.grid(row=0, column=0, sticky="nsew", padx=4, pady=4)
        self.graphiqueProjectileAstre.grid(row=1, column=0, sticky="nsew", padx=2, pady=2)
        
        # Permet au graphique d'occuper tout l'espace disponible.
        self.grid_rowconfigure([0,1], weight=1)
        self.grid_columnconfigure(0, weight=1)
    
    def miseAJour(self):
        """_Dessine les choix mis avec le nouveau t et update les choix"""
        self.optionProjectileAstre.miseAJour() 
        projectile, astre = self.optionProjectileAstre.choix()
        self.graphiqueProjectileAstre.dessiner(projectile, astre)
        

class GraphiqueProjectileAstre(ctk.CTkFrame):
    """
    _Creer un graphique de la distance entre 
    un projectile et un astre choisi._
    """
    
    def __init__(self, master, projectile:Projectile, astre:AstreFixe):
        super().__init__(master)
        self.master: FenetreSimulateur        
        
        # Figure = la zone de dessin, add_subplot(111) = un seul graphique (Axes) dedans
        # https://matplotlib.org/stable/api/figure_api.html
        self.fig = plt.Figure(figsize=(6,6), facecolor=FOND)
        self.ax = self.fig.add_subplot(111)
        
        # Marges fixes pour les titres des axes, réglées une seule fois (tight_layout à chaque image était lent)
        # https://matplotlib.org/stable/api/_as_gen/matplotlib.figure.Figure.subplots_adjust.html
        self.fig.subplots_adjust(left=0.08, right=0.89, top=0.89, bottom=0.08)
        
        self.canvas = FigureCanvasTkAgg(self.fig, master=self)
        NavigationToolbar2Tk(self.canvas, self, pack_toolbar=False).pack(side="bottom", fill="x")
        
        # pack empile les widgets ; fill="both" et expand=True : le graphique prend toute la place
        self.canvas.get_tk_widget().pack(fill="both", expand=True)
        
        # Historique des distances déjà calculées pour chaque couple projectile/astre.
        self.historique_distance = {}
        self.dessiner(projectile, astre)
        
        
    def dessiner(self, projectile:Projectile, astre:AstreFixe):
        """_Dessine le graphique, aussi met a jour les donner de distance entre astre et projecitle._"""
        
        t = self.master.master.barre_controle.t 
        temps_apparition = projectile.temps_apparition
        key = projectile.nom + "_" + astre.nom
        
        self.miseAJourDistance(projectile, astre)
        
        ax = self.ax
        ax.clear()
        
        # Axe X : du temps d'apparition jusqu'au temps courant (ou la fin de vie du projectile).
        # Axe Y : de 0 jusqu'à la distance maximale observée.
        ax.set(xlim=( temps_apparition, min(projectile.duree_vie + temps_apparition, t + 10)), ylim=(0, max(self.historique_distance[key]) + 1),
                        facecolor=FOND,
                        title=f"Distance de entre le projectile {projectile.nom} et l'astre {astre.nom} au jours {min(t,temps_apparition + projectile.duree_vie)}", 
                        xlabel="t (jours)", ylabel="y (UA)")
        
        # Texte en gris clair, sinon il est noir sur le fond bleu nuit
        # tick_params : https://matplotlib.org/stable/api/_as_gen/matplotlib.axes.Axes.tick_params.html
        ax.tick_params(colors="lightgray")
        for etiquette in (ax.title, ax.xaxis.label, ax.yaxis.label):
            etiquette.set_color("lightgray")
        
        # np.sqrt : racine carrée, pour pas que le projectile prenne tout la place
        taille = max(8, 20 * np.sqrt(projectile.taille))
        
        # Convertit le temps courant en indice valide dans l'historique.
        temps_en_indice = max(0, min(int(t- temps_apparition), int(temps_apparition + projectile.duree_vie)))
        temps_en_indice = min(
            temps_en_indice,
            len(self.historique_distance[key]) - 1
        )
        
        temps_point = min(int(temps_apparition + temps_en_indice), int(temps_apparition + projectile.duree_vie))
        
        # scatter dessine un point, annotate écrit un texte à côté
        ax.scatter(temps_point, self.historique_distance[key][temps_en_indice], taille, projectile.couleur, zorder=3)
        ax.annotate(projectile.nom, (temps_point, self.historique_distance[key][temps_en_indice]), xytext=(4, 2), textcoords="offset points", color="white", fontsize=7)
        
        # Trace la trajectoire passée du projectile.
        if len(self.historique_distance[key]) >= 1 and temps_apparition <= t:
            ax.plot([temps_apparition + i for i, _ in enumerate(self.historique_distance[key][:temps_en_indice + 1])], 
                    self.historique_distance[key][:(int(temps_en_indice + 1))],
                    color=projectile.couleur,
                    linewidth=0.8, alpha=0.7)
        ax.margins(x=0.01, y=0.01)
        
        self.canvas.draw_idle()  # redessine la figure dans la fenêtre dès que possible

    def miseAJourDistance(self, projectile:Projectile, astre:AstreFixe):
        """_met a jour le dict de distance entre projectile et astre_"""
        t = self.master.master.barre_controle.t 
        temps_apparition = projectile.temps_apparition
        key = projectile.nom + "_" + astre.nom
        
        # initialise d'une nouvelle combinaison de projectile/astre
        if key not in self.historique_distance:
            x, y, _, _ = projectile.historique[0]
            x_astre, y_astre = astre.position(temps_apparition)
            self.historique_distance[key] = [(((x-x_astre)**2 + (y-y_astre)**2)**0.5)]
        
        # Limite le nombre d'historiques conservés afin de réduire l'utilisation mémoire.
        if len(self.historique_distance) > 5: 
            del self.historique_distance[list(self.historique_distance.keys())[0]]
                        
        # met a jour la liste selon le nouveau temps
        while t >= len(self.historique_distance[key]) + temps_apparition and len(self.historique_distance[key]) < len(projectile.historique):
            x, y, _, _ = projectile.historique[len(self.historique_distance[key]) - 1]
            x_astre, y_astre = astre.position(len(self.historique_distance[key]) + temps_apparition - 1)
            self.historique_distance[key].append(((x-x_astre)**2 + (y-y_astre)**2)**0.5)


class OptionProjectileAstre(ctk.CTkFrame):
    """_Creer un frame avec tout les options pour changer l'astre ou le projectile. _
    """
    def __init__(self, master):
        super().__init__(master)
        self.master: FenetreSimulateur
        
        # defini les deux menu avec les astre / projectile comme choix
        texte(self, "Astre :").grid(row=1, column=0, padx=12, pady=3, sticky="nsew")
        self.astre = ChoixOptionMenu(self, self.master.master.simulateur.astres)
        self.astre.grid(row=1, column=1, padx=12, pady=3)
                
        texte(self, "Projectile :").grid(row=1, column=3, padx=12, pady=3, sticky="nsew")
        self.projectile = ChoixOptionMenu(self, self.master.master.simulateur.projectiles)
        self.projectile.grid(row=1, column=4, padx=12, pady=3)
        
        bouton(self, "Update", self.master.miseAJour).grid(row=1, column=5, sticky="nsew", padx=12, pady=3)
        
    def choix(self) -> tuple[Projectile, AstreFixe]:
        """_retourne le projectile et astrefixe choisi _
        """
        return self.projectile.choix, self.astre.choix
    
    def miseAJour(self) -> None:
        """_met a jour les choix selon les astres dans simulateur_
        """
        astre_sim = self.master.master.simulateur.astres
        projectile_sim = self.master.master.simulateur.projectiles
        # verifi si les listes sont deja les bonnes aussi non les mettre a jours avec les nouvelles listes
        if any([len(self.astre.astre_au_nom) != len(self.master.master.simulateur.astres), len(self.projectile.astre_au_nom) != len(projectile_sim)]):
            self.astre.change_list(astre_sim)
            self.projectile.change_list(projectile_sim)