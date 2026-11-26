import customtkinter as ctk
import tkinter as tk

from src.projectile import Projectile
from src.astre import AstreFixe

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
        
        
        
class ChoixOptionMenu(ctk.CTkOptionMenu):
    def __init__(self, master, list_astres: list[AstreFixe]| list[Projectile]):
        
        self.nom_astres = [astre.nom for astre in list_astres]# TODO
        self.astre_au_nom = {astre.nom: astre for astre in list_astres}
        super().__init__(master, values=self.nom_astres, command=self.menu_values)
        self.set(self.nom_astres[0])
        self.choix = self.astre_au_nom[self.nom_astres[0]]

    def menu_values(self, choix):
        self.choix = self.astre_au_nom[choix]

 
        