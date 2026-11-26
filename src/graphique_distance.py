from src.widgets import FOND, texte, tk, ctk
from src.projectile import Projectile 
from src.astre import AstreFixe


import tkinter.messagebox as messagebox
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg, NavigationToolbar2Tk

from src.astre import AstreFixe
from src.projectile import Projectile

from src.widgets import FOND, texte, ctk, bouton, ChoixOptionMenu

# importe FenetreSimulateur seulement quand il est demander, donc pas importer au debut
from typing import TYPE_CHECKING
if TYPE_CHECKING:
    from src.graphique import FenetreSimulateur

class GraphiqueProjectileAstre(ctk.CTkFrame):
    
    def __init__(self, master, projectile:Projectile, astre:AstreFixe):
        super().__init__(master)
        self.master: FenetreSimulateur
        ## verifi sil y a des projectiles et astres
        #
        #astres = self.master.simulateur.astres
        #projectiles = self.master.simulateur.projectiles
        #
        #if not astres:
        #    messagebox.showinfo("Le formulaire a echouer!", "Il n'y a pas d'astre en se moment", parent=self)
        #    self.destroy()
        #    return
        #elif not projectiles:
        #    messagebox.showinfo("Le formulaire a echouer!", "Il n'y a pas de projectile en se moment", parent=self)
        #    self.destroy()
        #    return
        
        #texte(self, "Astre :").grid(row=1, column=0, padx=12, pady=3, sticky="w")
        #self.astre = ChoixAstre(self, astres)
        #self.astre.grid(row=1, column=1, padx=12, pady=3)
        #        
        #texte(self, "Projectile :").grid(row=1, column=4, padx=12, pady=3, sticky="w")
        #self.projectile = ChoixProjecile(self, projectiles)
        #self.projectile.grid(row=2, column=5, padx=12, pady=3)
        
        
        
        
        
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
        
        # gere une liste de la distance entre le projectile et l'astre, met a jours avec les positions deja calculer
        self.historique_distance = {}
    
        self.miseAJourDistance

        self.dessiner(projectile, astre)
        
        
    def dessiner(self, projectile:Projectile, astre:AstreFixe):
        
        t = self.master.master.barre_controle.t 
        temps_apparition = projectile.temps_apparition
        key = projectile.nom + "_" + astre.nom
        
        self.miseAJourDistance(projectile, astre)
        
        ax = self.ax
        ax.clear()

        #limite est du temps dapparition au temps en se moment ou temps darret du projectile, et en y cest de 0 a la distance le plus grande
        ax.set(xlim=( temps_apparition, min(projectile.duree_vie, t + 10)), ylim=(0, max(self.historique_distance[key]) + 1),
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
        
        
        temps_en_ce_moment = int(t- temps_apparition) if int(t- temps_apparition) >= 0 else 0 # TODO comment trouver cela!!#!@$!#@S%$#$@!#$%^$%#@!~
        # scatter dessine un point, annotate écrit un texte à côté
        ax.scatter(t, self.historique_distance[key][temps_en_ce_moment], taille, projectile.couleur, zorder=3)
        ax.annotate(projectile.nom, (t, self.historique_distance[key][temps_en_ce_moment]), xytext=(4, 2), textcoords="offset points", color="white", fontsize=7)
        
        if len(self.historique_distance[key]) >= 1 and temps_apparition <= t:# TODO trouver comment faire les barre pour faire des bons dunitee
            ax.plot([temps_apparition + i for i, _ in enumerate(self.historique_distance[key][:temps_en_ce_moment + 1])], self.historique_distance[key][:(int(t- temps_apparition + 1))],
            color=projectile.couleur,
                    linewidth=0.8, alpha=0.7)
        
        ax.margins(x=0.01, y=0.01)
            
        self.canvas.draw_idle()  # redessine la figure dans la fenêtre dès que possible

    def miseAJourDistance(self, projectile:Projectile, astre:AstreFixe):
        
        
        
        t = self.master.master.barre_controle.t 
        temps_apparition = projectile.temps_apparition
        key = projectile.nom + "_" + astre.nom
        
        if key not in self.historique_distance:
            x, y, _, _ = projectile.historique[0]
            x_astre, y_astre = astre.position(temps_apparition)
            self.historique_distance[key] = [(((x-x_astre)**2 + (y-y_astre)**2)**0.5)]
        
        
        # enleve lelement le plus ancien pour pas utiliser trop de memoire
        if len(self.historique_distance) > 5: 
            del self.historique_distance[list(self.historique_distance.keys())[0]] # delete le premier element dans le dict
                        
        # met a jour la liste selon le nouveau temps # TODO voir dans physique si c fait comme cela
        while t >= len(self.historique_distance[key]) + temps_apparition and len(self.historique_distance[key]) < len(projectile.historique):
            x, y, _, _ = projectile.historique[len(self.historique_distance[key]) - 1]
            x_astre, y_astre = astre.position(len(self.historique_distance[key]) + temps_apparition - 1)
            self.historique_distance[key].append(((x-x_astre)**2 + (y-y_astre)**2)**0.5)
        



class WindowProjectileAstre(ctk.CTkToplevel):
    def __init__(self, master):
        super().__init__(master)
        self.master: FenetreSimulateur
        # verifi sil y a des projectiles et astres
        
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
        

        self.title(f"AstroLab : Distance de entre un projectile et un astre ")
        self.geometry("1400x800")
        self.protocol("WM_DELETE_WINDOW", self.destroy)  # NE PAS ENLEVER : ferme proprement la fenêtre
        self.lift()
        self.focus_force()
        self.grab_set()
        self.grab_release()
        
        
        self.choixProjectileAstre = ChoixProjectileAstre(self)
        projectile, astre = self.choixProjectileAstre.projectileAstreChoix()
        self.graphiqueProjectileAstre = GraphiqueProjectileAstre(self, projectile, astre)
        
        self.choixProjectileAstre.grid(row=0, column=0, sticky="nsew", padx=4, pady=4)
        self.graphiqueProjectileAstre.grid(row=1, column=0, sticky="nsew", padx=2, pady=2)
    
        self.grid_rowconfigure([0,1], weight=1)
        self.grid_columnconfigure(0, weight=1)
    
    def miseAJour(self):
            
        projectile, astre = self.choixProjectileAstre.projectileAstreChoix()
        self.graphiqueProjectileAstre.dessiner(projectile, astre)
        
        
class ChoixProjectileAstre(ctk.CTkFrame):
    def __init__(self, master):
        super().__init__(master)
        self.master: FenetreSimulateur
        
        
        texte(self, "Astre :").grid(row=1, column=0, padx=12, pady=3, sticky="nsew")
        self.astre = ChoixOptionMenu(self, self.master.master.simulateur.astres)
        self.astre.grid(row=1, column=1, padx=12, pady=3)
        #self.astre.configure(command= self.master.miseAJour)
                
        texte(self, "Projectile :").grid(row=1, column=3, padx=12, pady=3, sticky="nsew")
        self.projectile = ChoixOptionMenu(self, self.master.master.simulateur.projectiles)
        self.projectile.grid(row=1, column=4, padx=12, pady=3)
        #self.projectile.configure(command=self.master.miseAJour)
        
        bouton(self, "Update", self.master.miseAJour).grid(row=1, column=5, sticky="nsew", padx=2, pady=2)
        
    def projectileAstreChoix(self):
        return self.projectile.choix, self.astre.choix