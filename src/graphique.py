"""
Interface graphique du simulateur (Levy). Seulement l'affichage : la logique se branche avec command=...

Documentation officielle :
    customtkinter : https://customtkinter.tomschimansky.com/documentation/
    matplotlib dans tkinter : https://matplotlib.org/stable/gallery/user_interfaces/embedding_in_tk_sgskip.html
    matplotlib (Axes) : https://matplotlib.org/stable/api/axes_api.html
    numpy : https://numpy.org/doc/stable/reference/
    placement grid : https://tkdocs.com/tutorial/grid.html
"""

import tkinter.filedialog as filedialog
import tkinter.messagebox as messagebox
import customtkinter as ctk
import tkinter as tk
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg, NavigationToolbar2Tk

from src.astre import Astre, AstreFixe
from src.chargeur_csv import couleur_aleatoire, sauvegarder, sauvegarder_projectiles, os
from src.projectile import Projectile
from src.simulation import Simulation
from src.exceptions import DebutHistorique, FinHistorique, AutresAstre

FOND = "#0f1424"   # bleu nuit derrière les astres


def texte(master, contenu: str, taille: int = 13, gras: bool = False) -> ctk.CTkLabel:
    """
    Crée une étiquette de texte.

    CTkLabel : https://customtkinter.tomschimansky.com/documentation/widgets/label
    CTkFont : https://customtkinter.tomschimansky.com/documentation/utility-classes/font

    :param master:
    :param contenu: Texte de l'étiquette
    :param taille: Taille de l'étiquette
    :param gras: Si le texte devrait être en gras, comme pour un titre
    :return: L'étiquette générée
    """
    return ctk.CTkLabel(master, text=contenu, font=ctk.CTkFont(size=taille, weight="bold" if gras else "normal"))


def bouton(master, contenu: str, commande=None, couleur=None) -> ctk.CTkButton:
    """
    Crée un bouton.

    CTkButton : https://customtkinter.tomschimansky.com/documentation/widgets/button

    :param master:
    :param contenu: Texte inscrit sur le bouton
    :param commande: Fonction appelée au clic (None = rien pour l'instant)
    :param couleur: Couleur du bouton
    :return: Le bouton généré
    """

    return ctk.CTkButton(master, text=contenu, command=commande, width=100, fg_color=couleur)


def ligne_de_widgets(widgets) -> None:
    """
    Place les widgets fournis côte à côte, de gauche à droite.

    :param widgets: Les widgets à mettre en ligne
    """
    # grid(row, column) range un widget dans une case d'une grille : https://tkdocs.com/tutorial/grid.html
    for colonne, widget in enumerate(widgets):
        widget.grid(row=0, column=colonne, padx=4, pady=8)

class MenuOption(ctk.CTk):
    
    def __init__(self, master, **option):
        super().__init__((FOND,"#cbd3eb"))
        self.master = master
        self.option = option
        self.affiche_menu()
        
    def affiche_menu(self):
        barre_menu = tk.Menu(self.master,  tearoff= False )
               
        for nom_option, commandes in self.option.items():
            menu_cascade = tk.Menu(barre_menu, tearoff=False)
            barre_menu.add_cascade(label=nom_option, menu=menu_cascade)
            for nom, commande in commandes.items():
                if nom == "-":
                    menu_cascade.add_separator()
                else:
                    menu_cascade.add_command(label=nom, command=commande)
        self.master.config(menu=barre_menu)
                              

class GestionnaireObjets(ctk.CTkScrollableFrame):
    """
    Panneau de gauche : un tableau défilant avec une ligne par astre ou projectile.

    CTkScrollableFrame : https://customtkinter.tomschimansky.com/documentation/widgets/scrollableframe
    """

    COLONNES = ("Actif", "Nom", "Type", "Masse (MT)", "Distance (UA)", "Cible", "Couleur")

    def __init__(self, master):
        super().__init__(master, width=480, label_text="Objets")
        self.afficher()

    def afficher(self, astres=(), projectiles=()):
        """
        Efface le tableau puis le réécrit.

        :param astres:
        :param projectiles:
        :return:
        """

        # winfo_children = widgets contenus, destroy = les supprimer
        for widget in self.winfo_children():
            widget.destroy()

        for colonne, titre in enumerate(self.COLONNES):
            texte(self, titre, gras=True).grid(row=0, column=colonne, padx=6, sticky="w")

        for ligne, objet in enumerate(astres + projectiles, start=1):
            # CTkCheckBox (select = cocher) : https://customtkinter.tomschimansky.com/documentation/widgets/checkbox
            case = ctk.CTkCheckBox(self, text="", width=30, command=self.CommandeCase(objet))
            if objet.actif:
                case.select()
            case.grid(row=ligne, column=0)
            
            # np.linalg.norm : longueur du vecteur (x, y), donc distance au centre
            # https://numpy.org/doc/stable/reference/generated/numpy.linalg.norm.html
            est_astre = objet in astres
            distance = objet.distance if est_astre else np.linalg.norm(objet.pos0)
            cible = '-'
            if not est_astre:
                if objet.cible is not None:
                    cible = objet.cible.nom
            valeurs = (objet.nom, "astre" if est_astre else "projectile", f"{objet.masse:.3g}", f"{distance:.2f}", f"{cible}")
            
            for colonne, valeur in enumerate(valeurs, start=1):
                texte(self, valeur).grid(row=ligne, column=colonne, padx=6, sticky="w")
            # Pastille de couleur : une étiquette vide dont fg_color est la couleur de fond
            ctk.CTkLabel(self, text="", width=30, height=16, fg_color=objet.couleur, corner_radius=4
                         ).grid(row=ligne, column=len(self.COLONNES)-1)

    class CommandeCase:
        """
        Une classe-usine qui génère une fonction qui alterne l'état d'activité d'un Astre,
        mais demande que le graphique soit recalculé aussi. Utilisable comme commande pour un widget CTk.

        *"Toute opportunité d'utiliser une classe-usine est une bonne opportunité." - Moi, 2026*
        """
        def __init__(self, objet: Astre):
            self.objet: Astre = objet
            
        def __call__(self):
            if self.objet.actif:
                self.objet.actif = False
            else:
                self.objet.actif = True


class VueGraphique(ctk.CTkFrame):
    """
    Panneau du centre : le graphique matplotlib dans la fenêtre, avec la barre zoom/déplacement.
    """

    def __init__(self, master):
        super().__init__(master)

        # Figure = la zone de dessin, add_subplot(111) = un seul graphique (Axes) dedans
        # https://matplotlib.org/stable/api/figure_api.html
        self.fig = plt.Figure(figsize=(6, 6), facecolor=FOND)
        self.ax = self.fig.add_subplot(111)
        # Marges fixes pour les titres des axes, réglées une seule fois (tight_layout à chaque image était lent)
        # https://matplotlib.org/stable/api/_as_gen/matplotlib.figure.Figure.subplots_adjust.html
        self.fig.subplots_adjust(left=0.1, right=0.97, top=0.94, bottom=0.08)

        # FigureCanvasTkAgg met la figure dans tkinter, NavigationToolbar2Tk ajoute les boutons zoom/déplacement
        # https://matplotlib.org/stable/api/backend_tk_api.html
        self.canvas = FigureCanvasTkAgg(self.fig, master=self)
        NavigationToolbar2Tk(self.canvas, self, pack_toolbar=False).pack(side="bottom", fill="x")

        # pack empile les widgets ; fill="both" et expand=True : le graphique prend toute la place
        self.canvas.get_tk_widget().pack(fill="both", expand=True)

        self.dessiner()

    def dessiner(self, astres=(), projectiles=(), t: float = 0.0):
        """
        Dessine au temps t les orbites et les objets actifs avec leur nom.

        :param astres: Les AstreFixe à afficher
        :param projectiles: Les Projectiles à afficher
        :param t: Le moment auquel on souhaite illustrer le tout.
        """

        ax = self.ax
        ax.clear()

        actifs = [objet for objet in list(astres) + list(projectiles) if objet.actif]

        # Vue carrée qui contient l'astre le plus loin (+10 %)
        limite = 1.1 * max([np.linalg.norm(objet.position(t)) for objet in actifs if isinstance(objet, AstreFixe)] + [1])

        # Axes.set : https://matplotlib.org/stable/api/_as_gen/matplotlib.axes.Axes.set.html
        ax.set(xlim=(-limite, limite), ylim=(-limite, limite), aspect="equal", facecolor=FOND,
               title=f"t = {t} jours", xlabel="x (UA)", ylabel="y (UA)")

        # Texte en gris clair, sinon il est noir sur le fond bleu nuit
        # tick_params : https://matplotlib.org/stable/api/_as_gen/matplotlib.axes.Axes.tick_params.html
        ax.tick_params(colors="lightgray")
        for etiquette in (ax.title, ax.xaxis.label, ax.yaxis.label):
            etiquette.set_color("lightgray")

        # Trajectoire complète des projectiles déjà calculés
        # historique[:t, 0] = tous les x jusqua t, historique[:t, 1] = tous les y jusqua t: https://numpy.org/doc/stable/user/basics.indexing.html
        # plot relie les points par une ligne : https://matplotlib.org/stable/api/_as_gen/matplotlib.axes.Axes.plot.html
        for projectile in projectiles:

            
            temps_apparition = projectile.temps_apparition
            if projectile.actif and len(projectile.historique) > 1 and temps_apparition <= t:
                ax.plot(projectile.historique[:(int(t- temps_apparition + 1)), 0], projectile.historique[:(int(t- temps_apparition + 1)), 1], color=projectile.couleur,
                        linewidth=0.8, alpha=0.7)

        for objet in actifs:
            # np.sqrt : racine carrée, pour que le Soleil (taille 109) ne cache pas tout
            taille = max(8, 20 * np.sqrt(objet.taille)) if objet in astres else 25

            if objet in astres:
                x, y = objet.position(t)

                if objet.distance > 0:
                    # Circle + add_patch : cercle de l'orbite autour du Soleil ou du parent
                    # https://matplotlib.org/stable/api/_as_gen/matplotlib.patches.Circle.html
                    centre = objet.parent.position(t) if objet.parent else (0, 0)
                    ax.add_patch(plt.Circle(centre, objet.distance, fill=False, color=objet.couleur, alpha=0.4))

                # np.sqrt : racine carrée, pour que le Soleil (taille 109) ne cache pas tout
                taille = max(8, 20 * np.sqrt(objet.taille)) if objet in astres else 25

                # scatter dessine un point, annotate écrit un texte à côté
                ax.scatter(x, y, taille, objet.couleur, zorder=3)
                ax.annotate(objet.nom, (x, y), xytext=(4, 2), textcoords="offset points", color="white", fontsize=7)

            elif objet in projectiles:
                try:
                    x, y = objet.position(t)
                    ax.scatter(x, y, taille, objet.couleur, zorder=3)
                    ax.annotate(objet.nom, (x, y), xytext=(4, 2), textcoords="offset points", color="white", fontsize=7)
                except DebutHistorique:
                    x, y = objet.pos0
                    ax.scatter(x, y, taille, objet.couleur, zorder=3, marker="*")
                    ax.annotate(objet.nom, (x, y), xytext=(4, 2), textcoords="offset points", color="white", fontsize=7)
                except FinHistorique:
                    match objet.etat:
                        case "expire":
                            x, y = objet.historique[-1, 0], objet.historique[-1, 1]
                        case "hors systeme":
                            x, y = objet.historique[-1, 0], objet.historique[-1, 1]
                        case "collision":
                            x, y = objet.cible.position(t)
                        case _:
                            raise ValueError("État du projectile invalide!")
                    ax.scatter(x, y, taille, objet.couleur, zorder=3, marker="x")
                    ax.annotate(objet.nom, (x, y), xytext=(4, 2), textcoords="offset points", color="white", fontsize=7)

        self.canvas.draw_idle()  # redessine la figure dans la fenêtre dès que possible
        


class WindowProjectileAstre(ctk.CTkToplevel):
    
    def __init__(self, master, astre:AstreFixe, projectile:Projectile):
        super().__init__(master)
        
        self.title(f"AstroLab : Distance de entre le projectile {projectile.nom} et l'astre {astre.nom}")
        self.geometry("1400x800")
        self.protocol("WM_DELETE_WINDOW", self.destroy)  # NE PAS ENLEVER : ferme proprement la fenêtre
        
        # Figure = la zone de dessin, add_subplot(111) = un seul graphique (Axes) dedans
        # https://matplotlib.org/stable/api/figure_api.html
        self.fig = plt.Figure(figsize=(6, 6), facecolor=FOND)
        self.ax = self.fig.add_subplot(111)
        
        # Marges fixes pour les titres des axes, réglées une seule fois (tight_layout à chaque image était lent)
        # https://matplotlib.org/stable/api/_as_gen/matplotlib.figure.Figure.subplots_adjust.html
        self.fig.subplots_adjust(left=0.08, right=0.89, top=0.89, bottom=0.08)
        
        self.canvas = FigureCanvasTkAgg(self.fig, master=self)
        NavigationToolbar2Tk(self.canvas, self, pack_toolbar=False).pack(side="bottom", fill="x")
        self.master : FenetreSimulateur
        # pack empile les widgets ; fill="both" et expand=True : le graphique prend toute la place
        self.canvas.get_tk_widget().pack(fill="both", expand=True)
        
        # gere une liste de la distance entre le projectile et l'astre, met a jours avec les positions deja calculer
        self.historique_distance = []
        for t, etat in enumerate(projectile.historique):            
            x, y, _, _ = etat
            x_astre, y_astre = astre.position(t + projectile.temps_apparition)
            self.historique_distance.append(((x-x_astre)**2 + (y-y_astre)**2)**0.5)
    
        
        self.projectile = projectile
        self.astre = astre
    
        self.dessiner()
        
    def dessiner(self):
        
        
        projectile = self.projectile
        astre = self.astre
        t = self.master.barre_controle.t 
        temps_apparition = projectile.temps_apparition
        
        
        # met a jour la liste selon le nouveau temps # TODO voir dans physique si c fait comme cela
        while t >= len(self.historique_distance) + temps_apparition:
            x, y, _, _ = projectile.historique[len(self.historique_distance) - 1]
            x_astre, y_astre = astre.position(len(self.historique_distance) + temps_apparition - 1)
            self.historique_distance.append(((x-x_astre)**2 + (y-y_astre)**2)**0.5)
        
        ax = self.ax
        ax.clear()
        
        #limite est du temps dapparition au temps en se moment ou temps darret du projectile, et en y cest de 0 a la distance le plus grande
        ax.set(xlim=( temps_apparition, min(projectile.duree_vie, t + 10)), ylim=(0, max(self.historique_distance) + 1),
                        facecolor=FOND,
                        title=f"Distance de entre le projectile {projectile.nom} et l'astre {astre.nom}", 
                        xlabel="t (jours)", ylabel="y (UA)")
        
        # Texte en gris clair, sinon il est noir sur le fond bleu nuit
        # tick_params : https://matplotlib.org/stable/api/_as_gen/matplotlib.axes.Axes.tick_params.html
        ax.tick_params(colors="lightgray")
        for etiquette in (ax.title, ax.xaxis.label, ax.yaxis.label):
            etiquette.set_color("lightgray")
        
        # np.sqrt : racine carrée, pour pas que le projectile prenne tout la place
        taille = max(8, 20 * np.sqrt(projectile.taille))
        
        print(len(self.historique_distance))
        print([(int(t- temps_apparition))])
        
        # scatter dessine un point, annotate écrit un texte à côté
        ax.scatter(t, self.historique_distance[(int(t- temps_apparition))], taille, projectile.couleur, zorder=3)
        ax.annotate(projectile.nom, (t, self.historique_distance[(int(t- temps_apparition))]), xytext=(4, 2), textcoords="offset points", color="white", fontsize=7)
        
        if len(self.historique_distance) > 1 and temps_apparition <= t:# TODO trouver comment faire les barre pour faire des bons dunitee
            ax.plot([temps_apparition + i for i, _ in enumerate(self.historique_distance[:(int(t- temps_apparition + 1))])], self.historique_distance[:(int(t- temps_apparition + 1))],
            color=projectile.couleur,
                    linewidth=0.8, alpha=0.7)
        
        ax.margins(x=0.01, y=0.01)
            
        self.canvas.draw_idle()  # redessine la figure dans la fenêtre dès que possible



class DetailsProjectile(ctk.CTkFrame):
    """
    Panneau de droite : choix d'un projectile, ses informations et le bouton d'export.
    """

    INFOS = ("État", "Cible", "Position (UA)", "Vitesse (UA/j)", "Masse (MT)")

    def __init__(self, master, exporter=None):
        super().__init__(master)

        texte(self, "Projectile", 18, True).grid(row=0, column=0, columnspan=2, padx=12, pady=8, sticky="w")

        # CTkComboBox (liste déroulante) : https://customtkinter.tomschimansky.com/documentation/widgets/combobox
        self.choix = ctk.CTkComboBox(self, values=["Aucun projectile"], state="readonly")
        self.choix.grid(row=1, column=0, columnspan=2, padx=12, sticky="ew")
        self.valeurs = {}  # libellé -> étiquette où écrire la valeur
        for ligne, nom in enumerate(self.INFOS, start=2):
            texte(self, nom).grid(row=ligne, column=0, padx=12, pady=3, sticky="w")
            self.valeurs[nom] = texte(self, "—")
            self.valeurs[nom].grid(row=ligne, column=1, padx=12, sticky="w")

        bouton(self, "Exporter la trajectoire…", exporter
               ).grid(row=len(self.INFOS) + 2, column=0, columnspan=2, padx=12, pady=12)

    def afficher(self, noms=(), infos=None):
        # Remplit la liste des projectiles et les valeurs (« — » si une valeur manque).
        noms = list(noms) or ["Aucun projectile"]
        self.choix.configure(values=noms)
        self.choix.set(noms[0])  # set choisit l'élément affiché
        for nom, etiquette in self.valeurs.items():
            etiquette.configure(text=str((infos or {}).get(nom, "—")))


class BarreControle(ctk.CTkFrame):
    """
    Barre du bas : réinitialiser, reculer, jouer, arrêter, avancer, le pas dt et le temps actuel.
    """

    def __init__(self, master):
        super().__init__(master)
        self.master: FenetreSimulateur

        # CTkEntry (case où l'on écrit) : https://customtkinter.tomschimansky.com/documentation/widgets/entry
        self.pas_temps = ctk.CTkEntry(self, width=60)
        self.pas_temps.insert(0, "5")  # texte de départ
        self.pas_temps.bind("<FocusIn>", self.__commande_pause)

        # Défilement du temps
        self.defil = False

        # Variable de temps
        self.__t: int = 0

        # Boutons rangés par nom pour brancher la logique plus tard, ex. barre.boutons["jouer"].configure(command=...)
        self.boutons = {
            "reinitialiser": bouton(self, "Réinitialiser", commande=self.__commande_reinitialiser),
            "reculer": bouton(self, "◀ Reculer", commande=self.__commande_reculer),
            "jouer": bouton(self, "▶ Jouer", couleur="#2e8b57", commande=self.__commande_lecture),
            "arreter": bouton(self, "■ Arrêter", couleur="#c0392b", commande=self.__commande_arreter),
            "avancer": bouton(self, "Avancer ▶", commande=self.__commande_avancer)
        }
        self.temps = texte(self, "", gras=True)
        ligne_de_widgets(list(self.boutons.values()) + [texte(self, "pas de temps (jours)"), self.pas_temps, self.temps])
        self.afficher_temps(0)

    def afficher_temps(self, t: int):
        self.temps.configure(text=f"t = {t} jours")

    @property
    def t(self):
        return self.__t

    @t.setter
    def t(self, value):
        self.__t = max(0, min(value, int(self.master.simulateur.temps_max())))  # Garder t entre 0 et temps_max
        self.afficher_temps(self.__t)
        self.master.simulateur.calculer(value)
        self.master.vue.dessiner(*self.master.simulateur.astres_et_projectiles, self.t)
        
        if self.master.toplevel_window != None :
            if self.master.toplevel_window.winfo_exists():
                self.master.toplevel_window.dessiner()
                    

    # Commandes des boutons
    def __commande_reinitialiser(self):
        """Réinitialise le temps et force le graphique à se recalculer."""
        self.__commande_arreter()
        self.master.simulateur.reinitialiser()
        self.master.afficher(avec_cache=True)
        

    def __commande_arreter(self):
        """Arrête le défilement du temps et revient à t=0."""
        self.t = 0
        self.__commande_pause()

    def __commande_lecture(self):
        """Fait défiler le temps."""
        if not self.defil and self.t < self.master.simulateur.temps_max():
            self.defil = True
            self.mise_a_jour_lecture()
            self.boutons["jouer"].configure(text="⏸ Pause", command=self.__commande_pause)
        else:
            self.__commande_pause()

    def __commande_pause(self, evenement = None): # evenement permet d'etre utiliser avec pas_temps
        """Met sur pause le défilement du temps."""
        self.defil = False
        self.boutons["jouer"].configure(text="▶ Jouer", command=self.__commande_lecture)

    def __commande_avancer(self):
        """Avance de dt."""
        self.t += int(self.pas_temps.get())

    def __commande_reculer(self):
        """Recule de dt."""
        self.t -= int(self.pas_temps.get())

    def mise_a_jour_lecture(self):
        """Met à jour le temps à chaque 0.01 seconde"""
            
        print("ligne 380 pour arreter")
        if not str(self.focus_get()).startswith(str(self.boutons["jouer"])): ### mheeee je oense pas que ca je vais aimer ca:( 
            self.__commande_pause()
        
        if self.defil and self.t < self.master.simulateur.temps_max():
            if self.pas_temps.get() != '':
                self.t += int(self.pas_temps.get())
            self.after(10, self.mise_a_jour_lecture)  # programmé avant de dessiner : l'attente et le dessin se chevauchent
            
        else:
            self.__commande_pause()


class FormulaireProjectile(ctk.CTkToplevel):
    """
    Fenêtre « Lancer un projectile » : on saisit la position et la vitesse, le projectile part au temps actuel.
    La couleur est choisie automatiquement.

    CTkToplevel (fenêtre secondaire) : https://customtkinter.tomschimansky.com/documentation/windows/toplevel
    """

    # (clé, libellé, valeur proposée) ; repère : vitesse circulaire à 1 UA ≈ 0,0172 UA/j
    CHAMPS = (("nom", "Nom", "Projectile"), ("x0", "x (UA)", "1.5"), ("y0", "y (UA)", "0"),
              ("vx0", "vx (UA/j)", "0"), ("vy0", "vy (UA/j)", "0.014"), ("masse", "Masse (MT)", "0.001"),
              ("rayon", "Rayon (UA)", "0.000001"), ("duree_vie", "Durée de vie (jours)", "1000"))

    def __init__(self, master, lancer):
        super().__init__(master)
        self.title("Lancer un projectile")
        self.lancer = lancer  # fonction qui reçoit le nom et les nombres, et renvoie un message d'erreur ou None
        self.entrees = {}
        for ligne, (cle, libelle, defaut) in enumerate(self.CHAMPS):
            texte(self, libelle).grid(row=ligne, column=0, padx=12, pady=3, sticky="w")
            self.entrees[cle] = ctk.CTkEntry(self, width=160)
            self.entrees[cle].insert(0, defaut)
            self.entrees[cle].grid(row=ligne, column=1, padx=12, pady=3)
        self.erreur = ctk.CTkLabel(self, text="", text_color="#FF6B6B", wraplength=300)
        self.erreur.grid(row=len(self.CHAMPS), column=0, columnspan=2, padx=12)
        bouton(self, "Lancer", self.valider).grid(row=len(self.CHAMPS) + 1, column=0, columnspan=2, pady=10)
        self.after(100, self.grab_set)  # garde clavier et souris sur le formulaire une fois affiché

    def valider(self):
        """Vérifie les champs ; ferme la fenêtre si le projectile a été lancé, sinon affiche l'erreur."""
        nom = self.entrees["nom"].get().strip()
        try:
            # replace : accepte aussi la virgule décimale (1,5)
            nombres = {cle: float(entree.get().replace(",", ".")) for cle, entree in self.entrees.items() if cle != "nom"}
        except ValueError:
            nombres = None
        if not nom:
            erreur = "Le nom est obligatoire."
        elif nombres is None:
            erreur = "Position, vitesse, masse, rayon et durée de vie doivent être des nombres."
        elif nombres["duree_vie"] <= 0:
            erreur = "La durée de vie doit être strictement positive."
        else:
            erreur = self.lancer(nom, nombres)
        if erreur:
            self.erreur.configure(text=erreur)
        else:
            self.destroy()

class FormulaireProjectileEntreAstres(ctk.CTkToplevel):
    
    CHAMPS = (('nom', 'Nom du projectile', 'Projectile'), ("masse", "Masse (MT)", "0.001"), 
              ("rayon", "Rayon (UA)", "0.000001"), ("temps_de_vole", "Durée du trajet (jours)", "210"))\
                  
    def __init__(self, master, lancer_entre_astres, list_astres):
        super().__init__(master)
        self.title = "Lancer un projectile Entre Astres."
        self.lancer_entre_astres = lancer_entre_astres
        self.entrees = {}
        nb_ligne = 0
        for ligne, (cle, libelle, defaut) in enumerate(self.CHAMPS):
            texte(self, libelle).grid(row=ligne, column=0, padx=12, pady=3, sticky="w")
            self.entrees[cle] = ctk.CTkEntry(self, width=160)
            self.entrees[cle].insert(0, defaut)
            self.entrees[cle].grid(row=ligne, column=1, padx=12, pady=3)
            nb_ligne = ligne
        #pour les astres debut, cible,
        
        nb_ligne +=1
        texte(self, "Astres ou le projectile commence").grid(row = ligne + 1, column=0, padx=12, pady=3, sticky="w")
        self.astreDebut = ChoixAstre(self, list_astres)
        self.astreDebut.grid(row = ligne + 1, column=1, padx=12, pady=3)
        
        nb_ligne +=1
        texte(self, "Astres ou le projectile fini").grid(row = ligne + 2, column=0, padx=12, pady=3, sticky="w")
        self.astreCible = ChoixAstre(self, list_astres)
        self.astreCible.grid(row = ligne + 2, column=1, padx=12, pady=3)
        self.erreur = ctk.CTkLabel(self, text="", text_color="#FF6B6B", wraplength=300)
        
        nb_ligne +=1
        self.erreur.grid(row=len(self.CHAMPS) + 3, column=0, columnspan=2, padx=12)
        
        nb_ligne +=1
        bouton(self, "Lancer", self.valider).grid(row=len(self.CHAMPS) + 4, column=0, columnspan=2, pady=10)
        
        print(self.entrees["temps_de_vole"])
        
        self.after(100, self.grab_set)  # garde clavier et souris sur le formulaire une fois affiché
        
    def valider(self):
        nom = self.entrees["nom"].get().strip()
        try:
            # replace : accepte aussi la virgule décimale (1,5)
            nombres = {cle: float(entree.get().replace(",", ".")) for cle, entree in self.entrees.items() if cle != "nom"}
        except ValueError:
            nombres = None
        if not nom:
            erreur = "Le nom est obligatoire."
        elif nombres is None:
            erreur = "Masse, rayon et durée du trajet doivent être des nombres."
        elif nombres["temps_de_vole"] <= 0:
            erreur = "La durée de vie doit être strictement positive."
        elif self.astreCible.choix == self.astreDebut.choix:
            erreur = "... on ne peux pas lancer un projectile sur la meme astre." # TODO
        else:
            self.erreur.configure(text="Calcule en cour...   (+ le temps de vole est grand + que ca va etre long)") #TODO
            erreur = self.lancer_entre_astres(nom, nombres, self.astreDebut.choix, self.astreCible.choix)
        if erreur:
            self.erreur.configure(text=erreur)
        else:
            self.destroy()

class FormulaireDistanceAstreProjecile(ctk.CTkToplevel):
    

    def __init__(self, master, astres, projectiles, montrer_graphique):
        super().__init__(master)
        self.master: FenetreSimulateur
        if not astres:
            messagebox.showinfo("Le formulaire a echouer!", "Il n'y a pas d'astre en se moment", parent=self)
            self.destroy()
            return
        elif not projectiles:
            messagebox.showinfo("Le formulaire a echouer!", "Il n'y a pas de projectile en se moment", parent=self)
            self.destroy()
            return
        
        self.title = "Choix du projectile et de l'astre ."# TODO
        self.montrer_graphique = montrer_graphique
        self.entrees = {}
        
        texte(self, "Astre :").grid(row = 1, column=0, padx=12, pady=3, sticky="w")
        self.astre = ChoixAstre(self, astres)
        self.astre.grid(row = 1, column=1, padx=12, pady=3)
        
        texte(self, "Projectile :").grid(row = 2, column=0, padx=12, pady=3, sticky="w")
        self.projectile = ChoixProjecile(self, projectiles)
        self.projectile.grid(row = 2, column=1, padx=12, pady=3)
        
        self.erreur = ctk.CTkLabel(self, text="", text_color="#FF6B6B", wraplength=300)
        self.erreur.grid(row=3, column=0, columnspan=2, padx=12)
        
        bouton(self, "Faire Graphique", self.valider).grid(row=4, column=0, columnspan=2, pady=10)
        
        self.after(100, self.grab_set)  # garde clavier et souris sur le formulaire une fois affiché
    
    def valider(self):
        #TODO voir c il peux y avoir des chose a valider
        self.erreur.configure(text="Calcule en cour...   (+ le temps de vole est grand + que ca va etre long)") #TODO
        erreur = self.master.GraphiqueProjectile(self.astre.choix, self.projectile.choix)
        if erreur:
            self.erreur.configure(text=erreur)
        else:
            self.destroy()

# TODO changer cela    meme peux etre faire que les deux son la meme chose / prend une liste et fait sa comme sela    
class ChoixAstre(ctk.CTkOptionMenu):
    def __init__(self, master, list_astres_fixe):
        self.nom_astres = [astre.nom for astre in list_astres_fixe]# TODO
        self.astre_au_nom = {astre.nom: astre for astre in list_astres_fixe}
        super().__init__(master, values=self.nom_astres, command=self.menu_values)
        self.set(self.nom_astres[0])
        self.choix = self.astre_au_nom[self.nom_astres[0]]

    def menu_values(self, choix):
        self.choix = self.astre_au_nom[choix]

#TODO changer le projectiles au nom ou nom projectile
class ChoixProjecile(ctk.CTkOptionMenu):
    def __init__(self, master, list_projectiles : list[Projectile]):
        self.nom_projectiles = [projectile.nom for projectile in list_projectiles]
        self.projectiles_au_nom = {projectile.nom: projectile for projectile in list_projectiles}
        super().__init__(master, values=self.nom_projectiles, command=self.menu_values)
        self.set(self.nom_projectiles[0])
        self.choix = self.projectiles_au_nom[self.nom_projectiles[0]]
                
    def menu_values(self, choix):
        self.choix = self.projectiles_au_nom[choix]
        
class FenetreSimulateur(ctk.CTk):
    """
    Fenêtre complète : barre du haut, objets à gauche, graphique au centre, projectile à droite, contrôles en bas.
    CTk (fenêtre principale) : https://customtkinter.tomschimansky.com/documentation/windows/window
    """

    def __init__(self):
        super().__init__()
        self.title("AstroLab : Simulateur de projectiles dans l'espace")
        self.geometry("1400x800")
        self.protocol("WM_DELETE_WINDOW", self.quit)  # NE PAS ENLEVER : ferme proprement la fenêtre
        
        self.simulateur = Simulation()
        self.menu = MenuOption(self, Fichier = {
            "ouvrir_systeme": lambda: self.ouvrir_csv(self.charger),
            "enregistrer": self.enregistrer_csv,
                     
        }, Projectile = {
            "lancer projectile": lambda: FormulaireProjectile(self, self.lancer_projectile),
            "lancer projectile d'un astre a un autre": lambda: FormulaireProjectileEntreAstres(self, self.lancer_projectile_dune_astre, self.simulateur.astres),
            "-": None,
            "charger les projectiles a partir d'un csv": lambda: self.ouvrir_csv(self.charger_projectile),
            "enregistrer les projectiles dans csv": self.enregistrer_csv_projectiles,
        
        }, Graphique = { "Graphique selon la distance de projectile et d'un astre": lambda: FormulaireDistanceAstreProjecile(self, self.simulateur.astres, self.simulateur.projectiles, self.GraphiqueProjectile),
        })
        
        self.gestionnaire = GestionnaireObjets(self)
        self.vue = VueGraphique(self)
        self.details = DetailsProjectile(self, exporter=self.exporter_trajectoire)
        self.barre_controle = BarreControle(self)

        self.toplevel_window = None
        
        # sticky="nsew" : le panneau s'étire dans sa case ; columnspan=3 : la barre prend les 3 colonnes
        for colonne, panneau in enumerate((self.gestionnaire, self.vue, self.details)):
            panneau.grid(row=1, column=colonne, sticky="nsew", padx=4, pady=4)
        self.barre_controle.grid(row=2, column=0, columnspan=3, sticky="ew", padx=8, pady=4)

        # weight=1 : la ligne 1 et la colonne 1 (le graphique) grandissent avec la fenêtre
        self.grid_rowconfigure(1, weight=1)
        self.grid_columnconfigure(1, weight=1)

        self.cache = {
            "astres": [],
            "projectiles": [],
            "nom_fichier": "",
            "t": 0.0
        }

    def afficher(self, astres=(), projectiles=(), nom_fichier: str = "Aucun fichier", t: float = 0.0,
                 avec_cache: bool = False):
        """
        Remplit tous les panneaux avec les objets donnés.

        Régénère également la cache avec les paramètres fournis.

        :param avec_cache: Si True, rappelle la fonction en utilisant les paramètres en cache. À éviter si possible.
        :param astres: Les astres fixes à afficher
        :param projectiles: Les projectiles à afficher
        :param nom_fichier: Nom du fichier
        :param t: Le temps courant
        """
        if avec_cache:
            self.afficher(
                astres=self.cache["astres"],
                projectiles=self.cache["projectiles"],
                nom_fichier=self.cache["nom_fichier"],
                t=self.cache["t"])
        else:
            
            #self.barre_haut.afficher_fichier(nom_fichier, len(astres), len(projectiles))
            self.gestionnaire.afficher(astres, projectiles)
            self.vue.dessiner(astres, projectiles, t)
            infos = {"État": projectiles[0].etat, "Masse (MT)": f"{projectiles[0].masse:g}"} if projectiles else None
            self.details.afficher([projectile.nom for projectile in projectiles], infos)
            self.barre_controle.afficher_temps(t)
            self.menu.affiche_menu()
            
           
            # Cache
            self.cache["astres"] = astres
            self.cache["projectiles"] = projectiles
            self.cache["nom_fichier"] = nom_fichier
            self.cache["t"] = t

    def charger(self, chemin: str):
        """
        Charge un CSV dans la simulation, calcule les trajectoires puis affiche le tout à t = 0.

        :param chemin: Chemin du fichier CSV
        """
        self.simulateur.importer(chemin)
        self.simulateur.calculer(self.barre_controle.t)
        
        # os.path.basename garde seulement le nom du fichier : https://docs.python.org/3/library/os.path.html
        self.afficher(*self.simulateur.astres_et_projectiles, os.path.basename(chemin))
        self.barre_controle.t = 0

    def charger_projectile(self, chemin: str):
        self.simulateur.importer_projectile(chemin)
        self.simulateur.calculer(self.barre_controle.t)
        
        self.afficher(*self.simulateur.astres_et_projectiles)
        
    def ouvrir_csv(self, fct_charger):
        """Demande un fichier CSV et le charge dans la simulation."""
        # askopenfilename renvoie le chemin choisi ("" si annulé)
        # https://docs.python.org/3/library/dialog.html#tkinter.filedialog.askopenfilename
        chemin = filedialog.askopenfilename(filetypes=[("Fichiers CSV", "*.csv")], parent=self)
        if not chemin:
            return
        try:
            fct_charger(chemin)
        except (OSError, KeyError, ValueError) as erreur:  # OSError couvre FileNotFoundError et PermissionError
            messagebox.showerror("Le chargement a échoué !", str(erreur), parent=self)

    def enregistrer_csv(self):
        """Demande où enregistrer, puis écrit les astres et projectiles dans un CSV rechargeable."""
        # asksaveasfilename : defaultextension ajoute .csv si oublié
        # https://docs.python.org/3/library/dialog.html#tkinter.filedialog.asksaveasfilename
        chemin = filedialog.asksaveasfilename(defaultextension=".csv", filetypes=[("Fichiers CSV", "*.csv")], parent=self)
        if not chemin:
            return
        try:
            sauvegarder(self.simulateur, chemin)
        except (OSError, ValueError) as erreur:
            messagebox.showerror("L'enregistrement a échoué !", str(erreur), parent=self)

    def enregistrer_csv_projectiles(self):
        """demande ou enregistrer, et apres met les projectiles dans un csv"""
        chemin = filedialog.asksaveasfilename(defaultextension=".csv", filetypes=[("Fichiers CSV", "*.csv")], parent=self)
        if not chemin:
            return
        try:
            sauvegarder_projectiles(self.simulateur.projectiles, chemin)
        except (OSError, ValueError) as erreur:
            messagebox.showerror("L'enregistrement a échoué !", str(erreur), parent=self)

    def lancer_projectile(self, nom: str, n: dict):
        """
        Lance au temps actuel le projectile saisi dans le formulaire, avec une couleur choisie automatiquement.

        :param nom: Nom du projectile
        :param n: Nombres saisis (x0, y0, vx0, vy0, masse, rayon, duree_vie)
        :return: Un message d'erreur, ou None si le projectile a été lancé # TODO
        """
        if not self.simulateur.astres:
            return "Ouvrez d'abord un CSV qui contient des astres."
        objets = self.simulateur.astres + self.simulateur.projectiles
        if nom in [objet.nom for objet in objets]:
            return f"Le nom « {nom} » est déjà utilisé."
        couleur = couleur_aleatoire({objet.couleur for objet in objets})  # différente des couleurs déjà prises
        try:
            projectile = Projectile(nom, n["masse"], couleur, 0.5, n["rayon"], (n["x0"], n["y0"]), (n["vx0"], n["vy0"]),
                                    self.barre_controle.t, n["duree_vie"])
        except ValueError as erreur:  # masse ou rayon négatifs
            messagebox.showinfo("Le lancement à échouer!", erreur, parent=self)
            return
        self.simulateur.projectiles.append(projectile)
        self.simulateur.calculer(self.barre_controle.t)
        self.afficher(*self.simulateur.astres_et_projectiles, self.cache["nom_fichier"], self.barre_controle.t)
        return None


    def lancer_projectile_dune_astre(self, nom:str, n:dict, astre_debut:AstreFixe, astre_cible:AstreFixe):
        if not self.simulateur.astres:
            return "Ouvrez d'abord un CSV qui contient des astres."
        
        
        ### change pour quil y a une petite roulete qui choisi le nom de lastre que lon veux dans le petit menu #TODO donc pas besoin de le faire
        #liste_astre_nom = [astre.nom for astre in self.simulateur.astres.nom]
        #if nom_astre_debut not in liste_astre_nom:
        #    return f"le nom de l'astre ou le projectile commence ({nom_astre_debut}) n'existe pas."
        #if nom_astre_cible not in liste_astre_nom:
        #    return f"le nom de l'astre cibler ({nom_astre_cible}) n'existe pas."
        
        objets = self.simulateur.astres + self.simulateur.projectiles
        if nom in [objet.nom for objet in objets]:
            return f"Le nom « {nom} » est déjà utilisé."
        couleur = couleur_aleatoire({objet.couleur for objet in objets})  # différente des couleurs déjà prises
        try:
            projectile = Projectile(nom, n["masse"], couleur, 0.5, n["rayon"], [0,0], [0,0], # valeur falcultatif
                                            self.barre_controle.t, n["temps_de_vole"])
        except ValueError as erreur:  # masse ou rayon négatifs
            messagebox.showinfo("Le lancement à échouer!", erreur, parent=self)
            return
        
        try:
            # ajoute le projectiles a la liste si sa marche
            self.simulateur.projectiles.append(self.simulateur.trouve_projectile_entre_astre(projectile, astre_debut, astre_cible, n["temps_de_vole"]))
           
            print("etat :", self.simulateur.projectiles[-1].historique[0])

        except ValueError as e:
            return e
        except AutresAstre:
            print("Le projectile a toucher un autre astre que lui choisi")
        #self.simulateur.projectiles.append(projectile)
        self.simulateur.calculer(self.barre_controle.t)
        self.afficher(*self.simulateur.astres_et_projectiles, self.cache["nom_fichier"], self.barre_controle.t)
        return None
    
    def exporter_trajectoire(self):
        """Écrit la trajectoire du projectile choisi dans un CSV : une ligne par jour (t, x, y, vx, vy)."""
        nom = self.details.choix.get()
        projectile = next((p for p in self.simulateur.projectiles if p.nom == nom), None)
        if projectile is None or len(projectile.historique) < 2:
            messagebox.showinfo("Exporter la trajectoire", "Aucune trajectoire calculée pour ce projectile.", parent=self)
            return
        chemin = filedialog.asksaveasfilename(defaultextension=".csv", filetypes=[("Fichiers CSV", "*.csv")],
                                              initialfile=f"trajectoire_{nom}.csv", parent=self)
        if not chemin:
            return
        # Une ligne de l'historique par jour depuis l'apparition, d'où t = temps_apparition + numéro de ligne
        # np.arange(n) donne 0, 1, ..., n-1 : https://numpy.org/doc/stable/reference/generated/numpy.arange.html
        trajectoire = pd.DataFrame(projectile.historique, columns=["x", "y", "vx", "vy"])
        trajectoire.insert(0, "t", projectile.temps_apparition + np.arange(len(trajectoire)))
        try:
            trajectoire.to_csv(chemin, index=False)
        except OSError as erreur:
            messagebox.showerror("L'export a échoué !", str(erreur), parent=self)
        
        
    def GraphiqueProjectile(self, astre, projectile):
        
        if self.toplevel_window == None or not self.toplevel_window.winfo_exists():
            self.toplevel_window = WindowProjectileAstre(self, astre, projectile) # create window if its None or destroyed
        else:
            self.toplevel_window.focus() # if window exists focus it
        

# Aperçu de l'interface : « python -m src.graphique » depuis la racine du projet
if __name__ == "__main__":
    fenetre = FenetreSimulateur()
    fenetre.charger("donnees/systeme_solaire.csv")
    fenetre.mainloop()
