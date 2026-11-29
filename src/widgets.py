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
        
        
class MenuOption(ctk.CTk):
    """
    _Menu de la fenetre_
    """
    
    def __init__(self, master, **option):
        super().__init__((FOND,"#cbd3eb"))
        self.master = master
        self.option = option
        self.affiche_menu()
        
    def affiche_menu(self):
        barre_menu = tk.Menu(self.master,  tearoff= False)
        for nom_option, commandes in self.option.items():
            menu_cascade = tk.Menu(barre_menu, tearoff=False)
            barre_menu.add_cascade(label=nom_option, menu=menu_cascade)
            for nom, commande in commandes.items():
                if nom == "-":
                    menu_cascade.add_separator()
                else:
                    menu_cascade.add_command(label=nom, command=commande)
        self.master.config(menu=barre_menu)


class ChoixOptionMenu(ctk.CTkOptionMenu):
    """
    _Menu déroulant permettant de sélectionner un astre ou un projectile.
    L'attribut `choix` contient directement l'objet actuellement sélectionné._
    """
    def __init__(self, master, list_astres: list[AstreFixe]| list[Projectile]):
        
        self.nom_astres = [astre.nom for astre in list_astres]
        self.astre_au_nom = {astre.nom: astre for astre in list_astres}
        super().__init__(master, values=self.nom_astres, command=self.menu_values)
        self.set(self.nom_astres[0])
        self.choix = self.astre_au_nom[self.nom_astres[0]]

    def menu_values(self, choix):
        self.choix = self.astre_au_nom[choix]

    def change_list(self, list_astres: list[AstreFixe]| list[Projectile]):
        """
        _Remplace les éléments disponibles dans la liste déroulante
        et sélectionne le premier élément si la liste n'est pas vide._
        """
        self.nom_astres = [astre.nom for astre in list_astres]
        self.astre_au_nom = {astre.nom: astre for astre in list_astres}
                
        self.configure(values= self.nom_astres)
 
        