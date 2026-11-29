from src.projectile import Projectile
from src.astre import AstreFixe, G
from src.exceptions import HorsSystemeError, TempsMaximumAtteinte

import numpy as np

DISTANCE_MAX_AJOUTER = 10  # Distance en UA ajoutées pour les bornes maximales du projectile pour le considérer comme 'hors du système'


def calculer_trajectoire(projectile: Projectile, liste_astre: list[AstreFixe], prochain_t: int, dt: float = 0.1, temps_maximum: int = 3653, contacte_seulement_dernier_t = False) -> AstreFixe:
    
    """_Crée la trajectoire du projectile en calculant sa position et sa vitesse sous les gravités des astres du système.
    Les états calculés jusqu'au prochain temps sont enregistrés dans l'historique du projectile, s'il nest pas en se moment dans historique.
    AstreFixe: _modifi projectile.cible sil y a contact avec un astre fixe
    Aussi modifi la duree de vie selon sil touche un cibel ou non_ 

    Args:
        projectile (Projectile): _Projectille utiliser pour la trajectoire_
        liste_astre (list[AstreFixe]): _Système des astres fixes dans une liste_
        prochain_t (int) : _Prochain temps a calculer (borne) ex: calculer jusqua temps 10_
        dt (float, optional): _pas de temps entre les positions (en jour)_. Initialiser à 0.1 (recommandé pour la rapidité) si plus précis et un peux moins rapide -> 0.01.
        temps_maximum (int, optional): _nombre de position calculée maximum_. Initialisé à 3653 jours (10 ans).
        contacte_seulement_dernier_t(bool, optional): _resort si on veux quil contact seulement au dernier temps_

    Raises:
        HorsSystemeError: _si le projectile est hors du système._
        TempsMaximumAtteinte: _si le nombre de temps maximum a été atteint._
    """
    
    historique = projectile.historique
    if prochain_t - projectile.temps_apparition < 0: # verifi si le temps a calculer est un temps ou le projectile existe
        return 
    elif projectile.cible is not None: # verifi sil ya pas deja eu une colision
        return 
    elif len(historique) + (projectile.temps_apparition) > prochain_t: # verifi si la trajectoire au temps prochain_t est deja calculee 
        return 
    
    # Validation des arguments.
    if not isinstance(projectile, Projectile):
        raise ValueError("Physique : p doit etre un Projectile.")
    if not all(isinstance(astre, AstreFixe) for astre in liste_astre):
        raise ValueError(
            "Physique : Il faut que toutes les astres dans liste_astre soit des AstreFixe."
        )
    if not (isinstance(prochain_t, (int)) and isinstance(temps_maximum, int)):
        raise ValueError("Physique : prochain_t et temps_maximum doivent être des entiers.")
    if not isinstance(dt, (int, float)):
        raise ValueError("Physique : dt doit être un nombre.")
    if prochain_t < 0 or dt < 0 or temps_maximum < 0:
        raise ValueError("Physique : prochain_t, dt et temps_maximum doivent être positives.")

    Nb_iterations_enregistrement = int(1 / dt) # calcule qui determine le nombre iteration pour une journee

    # Distance maximale avant de considérer le projectile hors du système.
    astre_loin = max(liste_astre, key=lambda astre: astre.distance)
    distance_max = astre_loin.distance + DISTANCE_MAX_AJOUTER

    etat_au_temps = historique[-1]
    
    # Initialisation des variables de simulation.
    pos = historique[-1][:2]
    vit = historique[-1][2:]
    
    t = projectile.temps_apparition + len(historique) - 1  # en jour : les astres partent de leur position au lancement
    temps_max = projectile.duree_vie + projectile.temps_apparition
    
    nombre_diteration_max = int((temps_max)/ dt + 1) # nombre ditteration que la boucle peux faire pour le programme 
    nb_iterations = round((prochain_t - t) / dt)
    
    for i in range(int(projectile.temps_apparition/dt),int((projectile.temps_apparition/dt) + nb_iterations + 1)):# 1 = buffer 
        
        # Enregistre les coordonnées des astres ici, ce qui nous évite de les chercher constamment.
        astres_positions = [(astre, astre.position(t)) for astre in liste_astre]
        
        new_pos, new_vit = prochaine_pos_vit(pos, astres_positions, dt, vit)
        
        # fait les calcules selon si contacte_seulement_dernier_t est vrai ou faux
        if not contacte_seulement_dernier_t: 
            # peux avoir des contacte a nimporte quelle moment
            contacte, new_pos = est_en_contacte(pos, new_pos, projectile, astres_positions)
            if contacte is not None:                                    # s'il y a un contacte
                projectile.ajouter_etat(new_pos, new_vit)                   # ajoute la dernière position du projectile (sur l’astre)
                projectile.cible = contacte                                 # ajoute le contacte toucher
                projectile.duree_vie = round(t)                             # modifi la duree de vie pour la dureer qui a eu avant le contacte
                return None
            if new_pos[0] ** 2 + new_pos[1] ** 2 > distance_max**2:
               raise HorsSystemeError("Le projectile est hors du système.")
            if temps_max < t: 
                raise TempsMaximumAtteinte("Le nombre de temps maximum a été atteint.")
            
        else:
            # peux SEULEMENT avoir un contacte au dernier temps
            if projectile.temps_apparition+projectile.duree_vie - 0.1 < t and t <= projectile.temps_apparition+projectile.duree_vie:
                contacte, _ = est_en_contacte(pos, new_pos, projectile, astres_positions)
                if contacte is not None:                                # s'il y a un contacte
                    projectile.ajouter_etat(new_pos, new_vit)               # ajoute la dernière position du projectile (sur l’astre)
                    projectile.cible = contacte                             # ajoute le contacte toucher
                    projectile.duree_vie = round(t)                         # modifi la duree de vie pour la dureer qui a eu avant le contacte
                    return None
                
        # Enregistre seulement les positions une fois par jour
        if i % Nb_iterations_enregistrement == 0 and i != 0:
            projectile.ajouter_etat(new_pos, new_vit)
            
        pos, vit = new_pos, new_vit
        t += dt
    return None
    


def acceleration( pos: list[float], astres_positions: list[tuple[AstreFixe, tuple[float, float]]]) -> np.ndarray:
    """_Calcule l'accélération (en UA/j²) que les astres actifs exercent sur le projectile a la position _pos__

    Args:
        pos (list[float]): _la position x et y du projectile (en UA)_
        astres_positions (list[tuple[AstreFixe, tuple[float,float]]]): _liste qui contient toutes les positions des astres et les astres fixes du système_

    Returns:
        np.ndarray: _accélération x et y du projectile (en UA/j²)_

    Levy : fonction écrite pour regrouper les deux boucles d'accélération de prochaine_pos_vit.
    """
    # Un astre inactif n'attire pas
    actifs = [(astre.masse, pos_astre) for astre, pos_astre in astres_positions if astre.actif]
    if not actifs:
        return np.zeros(2)
    # Tous les astres d'un coup avec numpy (une boucle Python par astre était le plus lent du programme)
    masses = np.array([masse for masse, _ in actifs])
    vecteurs_astre_projectile = np.array([pos_astre for _, pos_astre in actifs]) - pos
    distances2 = (vecteurs_astre_projectile ** 2).sum(axis=1)
    masses[distances2 < 1e-12] = 0  # Pour eviter les divisions par 0 : un astre au même point n'attire pas
    distances2 = np.maximum(distances2, 1e-12)

    # Fg = Gm1m2/d**2 et a = F/m1, donc a = G * m2/d**2 dans la direction vecteur / d, soit G * m2 * vecteur / d**3.
    # @ (produit matriciel) additionne les contributions de tous les astres : https://numpy.org/doc/stable/reference/generated/numpy.matmul.html
    return (G * masses / distances2 ** 1.5) @ vecteurs_astre_projectile


def prochaine_pos_vit( pos: list[float], astres_positions: list[tuple[AstreFixe, tuple[float, float]]], dt: float, v: list[float] ) -> tuple[tuple]:
    """_Calcule la prochaine vitesse et la prochaine position du projectile en utilisant
    l’algorithme de Verlet pour sa conservation d’énergie à long terme. (Pour plus d’information, consulte la vidéo suivante : https://www.youtube.com/watch?v=ii-N61PeeQU&t=747s)

    Args:
        pos (list[float]): _la position x et y du projectile à ce moment (en UA)_
        astres_positions (list[tuple[AstreFixe, tuple[float,float]]]): _liste qui contient toutes les positions des astres et les astres fixes du systeme_
        dt (float): _pas de temps (en j)_
        v (list[float]): _vitesse du projectile (en UA/j)_

    Returns:
        _tuple_ (new_pos, new_vit) :
            _new_pos_ -> _nouvelle position x et y du projectile (en UA)_

            _new_vit_ -> _nouvelle vitesse x et y du projectile (en UA/j)_
    """
    # 1- Trouvons a(t) -> a
    a = acceleration(pos, astres_positions)

    # 2- Trouvons la position au temps t + dt -> new pos
    new_pos = pos + v * dt + 0.5 * a * dt**2

    # 3- Trouvons a(t + dt) -> new_a
    new_a = acceleration(new_pos, astres_positions)

    # 4- Trouvons v(t+dt) -> new_v
    new_v = v + 1 / 2 * (new_a + a) * dt

    return new_pos, new_v


def est_en_contacte( pos: list[float], new_pos: list[float], p: Projectile, astres_positions: list[tuple[AstreFixe, tuple[float, float]]]) -> AstreFixe:
    """_Vérifie s'il est en contact ou non en calculant si la trajectoire des deux points a des points avec l’astre le plus proche_

    Args:
        pos (list[float]): _Position x et y du projectile au moment précédant (en UA)_
        new_pos (list[float]): _Nouvelle position x et y du projectile maintenant (en UA)_
        p (Projectile): _Projectile lancé_
        astres_positions (list[tuple[AstreFixe, tuple[float,float]]]): _Liste qui contient toutes les positions des astres et les astres fixes du système_

    Returns:
        AstreFixe: _l'astre touché et la position où elle a toucher OU None s'il ne touche rien_
    """
    
    # Trouver l'astre le plus proche du projectile
    astre_proche = None
    astre_proche_position = None
    distance_min = float("inf")
    
    for astre_position in astres_positions:
        pos_astre = astre_position[1]
        dx, dy = pos_astre - new_pos
        d2 = dx * dx + dy * dy

        if d2 < distance_min:
            distance_min = d2
            astre_proche = astre_position[0]
            astre_proche_position = pos_astre
            
    rayon_max = astre_proche.rayon + p.rayon

    if abs(new_pos[0] - pos[0]) < 1e-12:  # si division par 0
        return None, new_pos

    # 1- Trouvons la fonction f(x) = ax + b qui relit _pos_ et _new_pos_
    a = (new_pos[1] - pos[1]) / (new_pos[0] - pos[0])
    b = pos[1] - a * pos[0]

    # 2- Trouvons l'équation du cercle pour l’astre                      -> (x - astre_position[0])**2 + (y - astre_position[1] )**2 = r**2
    # 3- Ensuite, nous allons remplacer le y dans liquation
    # du cercle pour la fct f(x)                                        -> (x - astre_position[0])**2 + (ax + b - astre_position[1] )**2 = r**2
    # 4- avec des simplifications, nous avons                           -> (1+a**2)*x**2 + (2*a*b - 2*astre_position[0] - 2*a*astre_position[1])*x + (astre_position[0]**2 + astre_position[1]**2 + b**2 - 2*b*astre_position[1] - rayon_max**2) = 0
    A = 1 + a**2
    B = 2 * a * b - 2 * astre_proche_position[0] - 2 * a * astre_proche_position[1]
    C = (
        astre_proche_position[0] ** 2
        + astre_proche_position[1] ** 2
        + b**2
        - 2 * b * astre_proche_position[1]
        - rayon_max**2
    )

    # 5- Par la formule du discriminant                                 -> discriminant = B**2 - 4AC
    discriminant = (B) ** 2 - 4 * (A) * (C)

    # Les tangences produisent parfois de faux positifs
    # à cause des trajectoires quasi verticales.
    if discriminant <= 0:
        return None, new_pos

    # 6- par la formule quadratique                                     ->  (x = (-B +_ sqrt(discriminant)) / (2*A))
    x1, x2 = float((-B + np.sqrt(discriminant)) / (2 * A)), float((-B - np.sqrt(discriminant)) / (2 * A))

    # 7- par l'équation f(x)                                             -> (f(x) = ax + b)
    y1, y2 = float(a * x1 + b), float(a * x2 + b)

    # 8- Calcule le rectangle englobant du segment [pos, new_pos].
    # Une intersection avec le cercle n'est valide que si elle
    # se trouve à l'intérieur de ces bornes.
    xmax, xmin = max(pos[0], new_pos[0]), min(pos[0], new_pos[0])
    ymax, ymin = max(pos[1], new_pos[1]), min(pos[1], new_pos[1])

    # 9- regarde si le point passant a f(x) et liquation du cercle est entre les deux positions _pos_ et _new_pos_
    condition1 = (max(xmin, min(x1, xmax)) == x1 and max(ymin, min(y1, ymax)) == y1)  # -> si xmin <= x1 <= xmax et ymin <= y1 <=ymax
    condition2 = (max(xmin, min(x2, xmax)) == x2 and max(ymin, min(y2, ymax)) == y2)  # -> si xmin <= x2 <= xmax et ymin <= y2 <=ymax

    if condition1:
        return astre_proche, (x1, y1)

    elif condition2:
        return astre_proche, (x2, y2)
    return None, new_pos

# --------------------------------------------- Calcule Du Projectile Entre Deux Astre ---------------------------------------------------

def calcule_trajectoire_entre_astres(projectile: Projectile, astre_debut: AstreFixe, astre_cible: AstreFixe, temps_de_vole:int, liste_astre: list[AstreFixe]):
    """
    _trouve le vecteur vitesse pour qu'un projectile puisse commencer de l'astre_debut et quil finisse sur astre_cible. 
        
        MANEUVRE:
        a l'aide de le probleme de Lambert, on trouve un vecteur vitesse environ dans la bonne direction,
        cependant le probleme de Lambert ne considere pas les forces datraction de dautre astre. 
        Alors, je le corige selon la marge derreur entre la position final du projectile et la position final de lastre_cible. _

    Args:
        projectile (Projectile): _projectile ou la vitesse_0 et la position_0 va etre changer_
        astre_debut (AstreFixe): _astre ou le projectile va commencer_
        astre_cible (AstreFixe): _astre ou le projecitle va finir_
        temps_de_vole (int): _temps de vole du projectile_
        liste_astre (list[AstreFixe]): _liste avec les astres de la simulation_
    """
       
    temps_apparition = projectile.temps_apparition
    
    masse_central = 0
    for planete in liste_astre:
        masse_central += planete.masse
    
    # determination de la direction en trouvant une vitesse selon une orbital qui part du centre de lastre du debut
    vitesse_temporaire = problematique_de_Lambert(astre_debut.position(temps_apparition), astre_cible.position(temps_apparition + temps_de_vole), temps_de_vole, masse_central)
    direction  = (vitesse_temporaire)/np.linalg.norm(vitesse_temporaire)
    
    # determination de la position du projectile pos_astre_debut + rayon_astre_debut + rayon_projectile + 1e-10(pour pas que le projectile touche lastre_debut)
    projectile.pos0 = astre_debut.position(temps_apparition) + direction * astre_debut.rayon + direction * projectile.rayon + direction * 1e-2
    
    # trouve la vitesse dans la bonne direction et force environ
    vitesse_initial = problematique_de_Lambert(projectile.pos0, astre_cible.position(temps_apparition + temps_de_vole), temps_de_vole, masse_central)
    
    pos_final = np.array([0,0])
    pos_final_cible = np.array([1,1])
    IT_MAX = 65  
    it = 0
    
    dt = 0.1 # pour avoir de la rapidite
    erreur = np.linalg.norm(pos_final_cible-pos_final)

    while erreur > (astre_cible.rayon/10)  and it < IT_MAX: # BOUCLE DE CORRECTION 
        projectile.vit0 = vitesse_initial
        projectile.reinitialiser()

        temps_contacte = calculer_trajectoire(
        projectile,            
        liste_astre,
        int(temps_apparition + temps_de_vole),
        dt,
        contacte_seulement_dernier_t=True
        )
        
        if projectile.cible is astre_cible:     # si la colision est lastre desirer :)
            break
        elif projectile.cible is not None:      # s'il y a une colision mais ce nest pas la bonne astre 
            return projectile                   #       (on retourne pareille car c'est mieux toucher quelque chose que de ne rien toucher) 
        else :        
            pos_final = projectile.historique[int(temps_de_vole)][:2]
            pos_final_cible = astre_cible.position(temps_apparition + temps_de_vole)
            
            
            erreur = np.linalg.norm(pos_final_cible-pos_final)          # distance entre les deux pos_final
            
            vitesse_initial = correction(pos_final, pos_final_cible, temps_de_vole, vitesse_initial) # corrige 
    
        it += 1
    
     
    return projectile


def correction(pos_final: np.array, pos_final_cible: np.array, temps_voulu: int, vitesse:np.array):
    """
    _Corrige la vitesse initiale du projectile en fonction
    de l'écart entre la position calculée et la position cible.

    Utilisé dans la boucle itérative de correction de la trajectoire._

    Args:
        pos_final (_np.array_): _position final du projectile (x, y)_
        pos_final_cible (_int_): _position final de lastre cible (x, y)_
        temps_voulu (_np.array_): _temps voulu (jours)_
        vitesse (_np.array_): _vitesse en se moment_

    Returns:
        _np.array_: _vitesse corriger_
    """
    
    erreur = pos_final_cible - pos_final
    correction_vec = erreur/temps_voulu # vecteur en vitesse de correction selon lerreur
    
    if np.linalg.norm(erreur) > 0.001:                      # sil est gros pas trop changer vite
        return vitesse + 0.25*correction_vec                # sil est moyen chnager un peux plus vite
    elif np.linalg.norm(erreur) > 0.0001:
        return vitesse + 0.350*correction_vec               # sil est petit changer beaucoup
    return vitesse + 0.450*correction_vec


#________________________ Le problème de Lambert __________________________________

# 3.1.1. Computational Algorithm 1 de la page 92
def C(psi, H_0 = 1/2, eta = 3, tolerance = 1e-12, M = 100):
    """
    _Calcule une fonction de Stumpff par développement en série._
        
    Les fonctions de Stumpff sont utilisées dans la formulation universelle
    du problème de Lambert afin de traiter de façon uniforme les trajectoires
    elliptiques, paraboliques et hyperboliques.
        
    Detail -> https://www.academia.edu/103281934/Lambert_Universal_Variable_Algorithm pdf_

    Args:
        psi (_float_): _variable que l'algorithme cherche_
        H_0 (_float_, optional): _constante pour le Cn(ψ)_. Defaults to 1/2 pour C2.
        eta (int, optional): _constante pour le Cn(ψ)_. Defaults to 3 pour C2.
        tolerance (_float_, optional): _tolerance derreur_. Defaults to 1e-12.
        M (int, optional): _nombre pour limiter les iterrations dans la serie de Stumpff_. Defaults to 100.

    Returns:
       C _float_: _solution d'un equation (elipse, hyperbole....)_
    """    
    H = C = H_0
    K = 2
    L = eta
    N = None
    
    for i in range(1, M + 1):
        H = - psi * H / (2 * K * L)
        if np.abs(H) <= tolerance:
            N = i
            break
        
        C += H 
        K += 1
        L += 2
    if N is None:
        raise ValueError("Physique - C() : N is None. ")
    return C


def C2_and_C3_serie(psi):
    """
    _Calcule directement C₂(ψ) et C₃(ψ) avec la série de Stumpff.
    Cette méthode est précise lorsque |ψ| est suffisamment petit._
    """
    C2 = C(psi, H_0=1/2, eta=3)
    C3 = C(psi, H_0=1/6, eta=5)
    return C2, C3 

# 3.1.2. Computational Algorithm 2 
def C2_and_C3(psi, psi_max):
    """
    _Réduit d'abord ψ tant qu'il est trop grand pour que la série
    de Stumpff converge efficacement, puis reconstruit C₂ et C₃
    à l'aide des formules de duplication.
    """
    
    K = 0 
    
    # etape 2-5
    while np.abs(psi) > psi_max:
        K += 1 
        psi /= 4
    C2, C3 = C2_and_C3_serie(psi)
    
    # etape 6-11
    while not K == 0:
        K -= 1
        new_C2 = 0.5 * (1 - psi * C3) ** 2 # (2.18)
        new_C3 = (C2 + C3 - psi * C3 * C2)/ 4 # (2.17)
        
        C2 = new_C2
        C3 = new_C3
        psi *= 4
    return C2, C3


#  3.2.1. Computational Algorithm 3
#  solution of a Lambert problem using the bisection technique
def problematique_de_Lambert(vec_r_0, vec_r, temps_voulu, masse_astre_central, psi_0 = 0, psi_max = 4 * np.pi**2, psi_min = -4 * np.pi**2, tm = 1, M = 100,  tolerance = 1e-12):
    """
    _Trouve le vecteur vitesse du projectile selon le probleme de Lambert_

    Args:
        vec_r_0 (_type_): _le vecteur de la positionn inicial_
        vec_r (_type_): _le vecteur de la position final_
        temps_voulu (_type_): _le temps entre le l'ancement et l'impact_
        masse_astre_central (_type_): _la masse de lastre central (pour calculer mu)_
        psi_0 (_type_): _la valeur de psi inicial_
        psi_max (_type_): _la valeur max de psi_
        psi_min (_type_): _la valeur min de psi_
        tm (float): _deside si choisir le chemain le plus long(tm = -1) ou plus cour(tm = +1)_
        M (_type_): _nombre pour limiter les iterrations dans la serie de Stumpff. recomander 100_ 
        tolerance (_type_): _tolerance des insertitudes_
        mu (_type_): _gravitational parameter (universal gravitational constant times the sum of the two masses)_
    """
    
    # etape 1-5
    r_0 = np.linalg.norm(vec_r_0)
    r = np.linalg.norm(vec_r)
    
    if r_0 == 0 or r == 0:
        raise ValueError("Physique - problematique_de_Lamber(): il y a une donnee a la position (0,0)")
    
    gamma = np.dot(vec_r_0, vec_r)/(r * r_0)
    beta = tm*(1- gamma**2)**0.5
    A = tm * (r*r_0*(1 + gamma))**0.5
    mu = G * masse_astre_central
    psi_m = 0.1
    
    # etape 6
    if A == 0:
        raise ValueError("Physique - problematique_de_Lambert(): on ne peux pas calculer l'orbitre. ") 
    
    # etape 7
    for i in range(1, M + 1):
        
        psi = psi_0
        C2, C3 = C2_and_C3(psi, psi_m)
        B = r_0 + r + A*(psi*C3 - 1)/(C2**0.5)
        
        if A > 0 and B < 0:
            while B <= 0 :
                
                psi_min = psi
                psi = psi_0 = (psi_max + psi)/2
                C2, C3 = C2_and_C3(psi, psi_m)
                B = r_0 + r + A*(psi*C3 - 1)/(C2**0.5)
        
        chi = (B/C2)**0.5
        temps_calculer = (1/(mu)**0.5)*(chi**3 * C3 + A * B**0.5) 
        
        if np.abs(temps_voulu - temps_calculer) < tolerance: 
            break
        if temps_calculer <= temps_voulu :
            psi_min = psi
        else:
            psi_max = psi
        psi_0 = psi = (psi_max + psi_min)/2
    
    # etape 8 
    # Multiplicateurs de Lagrange -> https://gereshes.com/2018/06/25/lagrange-fg-solution-the-2-body-problem/
    F_fct = 1 - B/r_0
    G_fct = A * (B/mu) **0.5
    
    vitesse_depart = (1/G_fct) * (vec_r - (vec_r_0*F_fct))
    return vitesse_depart



""" ========================================================== DEBUG ==========================================================  """
# Test pour visualiser un projectile dans matplotlib : se lance seulement avec « python -m src.physique », pas a l'import
if __name__ == "__main__":
    import matplotlib.pyplot as plt

    pos_depart = None  # si None -> met la position du projectile a droite de la terre dune distance de 2* le rayon de la terre
    vit_depart = [
        0,
        0.01,
    ]  # [0.01, 0] == contact avec soleil, [0.01,0.01] == touche jamais rien, [0.00012,-0.017] == a peu pres le rond de la terre, [0,0] touche la terre

    # Creation des astres
    soleil = AstreFixe(
        nom="Soleil",
        masse=333000,
        couleur="jaune",
        taille=20,
        rayon=0.005,
        distance=1e-32,
        periode=0,
    )

    terre = AstreFixe(
        nom="Terre",
        masse=1,
        couleur="bleu",
        taille=8,
        rayon=0.00005,
        distance=1.0,
        periode=365.25,
    )
    
    mars = AstreFixe(
            nom="Mars",
            masse=0.107,
            couleur="darkorange",
            taille=0.533,
            rayon=0.00002270219,
            distance=1.52,
            periode=687.0,
        )

    # Position de départ
    if pos_depart == None:

        pos_terre = terre.position(0)

        # Décale le projectile juste en dehors de la Terre
        direction = pos_terre / np.linalg.norm(pos_terre)

        pos_depart = pos_terre + direction * terre.rayon * 2

    # Projectil
    projectile = Projectile(
        nom="Meteor",
        masse=0.001,
        couleur="red",
        taille=3,
        rayon=0.00001,
        pos0=[0,0],
        vit0=[0,0],
        temps_apparition=0,
        duree_vie=1000,
    ) 
    
    
    impact = None
    try:
        temps_apparition = 180
        astre_debut = mars
        astre_cible = terre
        projectile = calcule_trajectoire_entre_astres(projectile, astre_debut, astre_cible, temps_apparition, [soleil, terre, mars])
    
        print(projectile.historique)
    
        calculer_trajectoire(
                        projectile,
                        [soleil, terre, mars],
                        int(temps_apparition+1),
                        0.01
                        )
    
    except (TempsMaximumAtteinte, HorsSystemeError) as e:
        print("O NON :( : ", e, "\n")

    impact = projectile.cible
    
    if impact is None:
        print("aucun impact")
    else:
        print(f"impact sur : {impact.nom}")
    print(f"nombre detats : {len(projectile.historique) - 1}")

    print("\netat initial :")
    print(projectile.historique[0])

    print("\netat final :")
    print(projectile.historique[-1])

    # trasse la trajectoire du projectile
    x = [position[0] for position in projectile.historique]
    y = [position[1] for position in projectile.historique]

    # Trasse la terre pour 1 ans
    x_terre = [terre.position(i)[0] for i in range(int(temps_apparition + 1))]
    y_terre = [terre.position(i)[1] for i in range(int(temps_apparition + 1))]

    # extremome de la Terre selon la rayon (le bleu dans le graphique)
    x_rond = []
    for pos in x_terre:
        x_rond.extend([pos, pos + terre.rayon, pos, pos - terre.rayon])
    y_rond = []
    for pos in y_terre:
        y_rond.extend([pos + terre.rayon, pos, pos - terre.rayon, pos])
        
    # Trasse la terre pour 1 ans
    x_terre = [terre.position(i)[0] for i in range(int(temps_apparition + 1))]
    y_terre = [terre.position(i)[1] for i in range(int(temps_apparition + 1))]
    
    x_mars = [mars.position(i)[0] for i in range(int(temps_apparition + 1))]
    y_mars = [mars.position(i)[1] for i in range(int(temps_apparition + 1))]


    x_soleil = [soleil.position(i)[0] for i in range(int(366))]
    y_soleil = [soleil.position(i)[1] for i in range(int(366))]

    plt.plot(x, y, "o--", color="r", label=projectile.nom)
    plt.plot(x_rond, y_rond, "o")
    
    plt.plot(x, y, "o--", color="m", label=projectile.nom)
    plt.plot(x_mars, y_mars, "o", label= mars.nom)

    plt.plot(x_terre, y_terre, "o-.", color="g", label=terre.nom)
    plt.plot(x_soleil, y_soleil, "o-.", color="y", label=soleil.nom)
    
    plt.legend()

    plt.show()