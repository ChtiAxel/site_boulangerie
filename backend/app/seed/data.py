"""Demo content for the fictional bakery « Au Pain de Dunkerque ».

Photos are free-licence files from Wikimedia Commons (CC0, CC BY or CC BY-SA). Author and
licence come from the Commons file page; `source_url` is that page. The credit format is
"<Auteur>, <licence>, via <source>". Photos live in ./photos and are re-encoded to at most
1600 px wide (the Craquelin source is only 667 px wide) and the sandwich photo is cropped.
"""

from datetime import time
from urllib.parse import quote

CATEGORIES = ["Pains", "Viennoiseries", "Pâtisseries", "Salé"]
TAGS = ["Nouveau", "De saison", "Bio", "Fait maison"]

# weekday: 0 = Monday ... 6 = Sunday. Monday closed.
_DAY = [(time(7, 0), time(13, 0)), (time(15, 30), time(19, 30))]
WEEKLY_HOURS: dict[int, list[tuple[time, time]]] = {
    0: [],
    1: _DAY,
    2: _DAY,
    3: _DAY,
    4: _DAY,
    5: _DAY,
    6: [(time(7, 0), time(12, 30))],
}
EXCEPTION_LABEL = "Réveillon"
EXCEPTION_SLOT = (time(7, 0), time(16, 0))


def _commons(title: str) -> str:
    return "https://commons.wikimedia.org/wiki/" + quote(title.replace(" ", "_"), safe=":/(),'-_.")


def _p(
    name,
    category,
    price_cents,
    portion,
    description,
    ingredients,
    allergens,
    tags,
    photo,
    author,
    licence,
    commons_title,
    featured=False,
):
    # CC BY / CC BY-SA: say the photo was modified (all are re-encoded; one is also cropped).
    change = "recadrée, adaptée" if photo == "sandwich-jambon-beurre" else "adaptée"
    return {
        "name": name,
        "category": category,
        "price_cents": price_cents,
        "portion": portion,
        "description": description,
        "ingredients": ingredients,
        "allergens": allergens,
        "tags": tags,
        "photo": f"{photo}.jpg",
        "credit": f"{author}, {licence}, via Wikimedia Commons ({change})",
        "source_url": _commons(commons_title),
        "featured": featured,
    }


PRODUCTS = [
    # ---------------------------------------------------------------- Pains
    _p(
        "Baguette tradition", "Pains", 130, "250 g",
        "Croûte fine et bien dorée, mie souple et alvéolée. La pâte repose longuement avant "
        "d'être façonnée à la main, puis cuite au four à sole.",
        "Farine de blé, eau, sel, levure.",
        ["gluten"], ["Fait maison"],
        "baguette-tradition", "jules / stonesoup", "CC BY 2.0", "File:Baguettes - stonesoup.jpg",
        featured=True,
    ),
    _p(
        "Pain de campagne", "Pains", 360, "600 g",
        "Une grosse boule à la croûte épaisse, au goût franc de blé et de levain. "
        "Elle se garde plusieurs jours et accompagne aussi bien le fromage que la soupe.",
        "Farine de blé, farine de seigle, levain, eau, sel.",
        ["gluten"], ["Fait maison"],
        "pain-de-campagne", "Zantastik", "CC BY-SA 3.0", "File:Boule de campagne 01.jpg",
        featured=True,
    ),
    _p(
        "Pain de seigle", "Pains", 390, "400 g",
        "Une mie dense et légèrement acidulée sous une croûte farinée et craquelée. "
        "Il se marie bien avec le beurre salé, le saumon fumé ou un bon maroilles.",
        "Farine de seigle, farine de blé, levain, eau, sel.",
        ["gluten"], ["Fait maison"],
        "pain-de-seigle", "Jean Weber", "CC BY 2.0",
        "File:2008 Pain de seigle de Thiézac-2-cliche Jean Weber.jpg",
    ),
    _p(
        "Pain complet", "Pains", 380, "400 g",
        "Pétri avec de la farine complète bio et du levain naturel. "
        "Une mie serrée, un goût de céréale prononcé, idéal au petit-déjeuner.",
        "Farine de blé complète bio, levain, eau, sel.",
        ["gluten"], ["Bio", "Fait maison"],
        "pain-complet", "Aeroceanaute", "CC BY-SA 4.0", "File:Pain complet bio.jpg",
    ),
    # --------------------------------------------------------- Viennoiseries
    _p(
        "Croissant au beurre", "Viennoiseries", 140, "1 pièce",
        "Feuilleté au beurre, doré et croustillant à l'extérieur, fondant à cœur. "
        "Tourné à la main, il sort du four toute la matinée.",
        "Farine de blé, beurre, lait, sucre, levure, sel, œufs (dorure).",
        ["gluten", "lait", "oeufs"], ["Fait maison"],
        "croissant-au-beurre", "Herry Wibisono (herryway)", "CC0",
        "File:Croissants au beurre (18953292873).jpg",
        featured=True,
    ),
    _p(
        "Pain au chocolat", "Viennoiseries", 150, "1 pièce",
        "La même pâte feuilletée que le croissant, roulée autour de deux bâtons de chocolat noir.",
        "Farine de blé, beurre, chocolat noir (pâte de cacao, sucre, beurre de cacao, "
        "lécithine de soja), lait, sucre, levure, sel, œufs (dorure).",
        ["gluten", "lait", "oeufs", "soja"], ["Fait maison"],
        "pain-au-chocolat", "Luc Viatour", "CC BY-SA 3.0", "File:Pain au chocolat Luc Viatour.jpg",
        featured=True,
    ),
    _p(
        "Pain aux raisins", "Viennoiseries", 160, "1 pièce",
        "Une spirale de pâte feuilletée garnie de crème pâtissière et de raisins secs.",
        "Farine de blé, beurre, lait, crème pâtissière (lait, œufs, sucre, farine de blé), "
        "raisins secs, sucre, levure, sel, œufs (dorure).",
        ["gluten", "lait", "oeufs"], ["Fait maison"],
        "pain-aux-raisins", "Arnaud 25", "CC0", "File:Pain aux raisins 02.jpg",
    ),
    _p(
        "Chausson aux pommes", "Viennoiseries", 190, "1 pièce",
        "Pâte feuilletée repliée sur une compote de pommes cuite doucement, avec un peu de sucre.",
        "Farine de blé, beurre, eau, sel, pommes, sucre, œufs (dorure).",
        ["gluten", "lait", "oeufs"], ["De saison", "Fait maison"],
        "chausson-aux-pommes", "fugzo", "CC BY 2.0", "File:Chausson aux pommes.jpg",
    ),
    _p(
        "Brioche Nanterre", "Viennoiseries", 420, "350 g",
        "Une brioche en pain de mie, moelleuse et bien beurrée, "
        "avec ses petites boules dorées sur le dessus. Délicieuse en tranches, nature ou grillée.",
        "Farine de blé, beurre, œufs, sucre, lait, levure, sel.",
        ["gluten", "lait", "oeufs"], ["Fait maison"],
        "brioche-nanterre", "Msayago10", "CC BY-SA 4.0", "File:Brioche Nanterre.jpg",
    ),
    _p(
        "Craquelin", "Viennoiseries", 170, "1 pièce",
        "Un feuilleté doré façonné en huit, à la manière du craquelin boulonnais. "
        "Légèrement sucré, il se croque tiède.",
        "Farine de blé, beurre, eau, sucre, sel, œufs (dorure).",
        ["gluten", "lait", "oeufs"], ["Fait maison"],
        "craquelin", "FR", "CC BY-SA 4.0", "File:Craquelin boulonnais.jpg",
    ),
    # ----------------------------------------------------------- Pâtisseries
    _p(
        "Paris-Brest", "Pâtisseries", 480, "pour 1 personne",
        "Une couronne de pâte à choux garnie d'une crème mousseline au praliné, "
        "parsemée d'amandes effilées.",
        "Pâte à choux (eau, beurre, farine de blé, œufs, sel), crème mousseline "
        "(lait, œufs, sucre, beurre, praliné de noisettes), amandes effilées, sucre glace.",
        ["gluten", "lait", "oeufs", "fruits_a_coque"], ["Fait maison"],
        "paris-brest", "Deror_avi", "CC BY-SA 4.0", "File:Paris-Brest IMG 0876.JPG",
        featured=True,
    ),
    _p(
        "Flan pâtissier", "Pâtisseries", 290, "1 part",
        "Une crème épaisse à la vanille sur une pâte sablée, cuite jusqu'à ce que le dessus "
        "dore légèrement.",
        "Lait, œufs, sucre, farine de blé, amidon de maïs, beurre, vanille.",
        ["gluten", "lait", "oeufs"], ["Fait maison"],
        "flan-patissier", "Gouglov", "CC0", "File:Flan pâtissier bron.jpg",
    ),
    _p(
        "Tarte au sucre", "Pâtisseries", 290, "1 part",
        "Un clin d'œil au goûter du Nord : une pâte briochée tapissée de sucre et de crème, "
        "dorée au four. À manger encore tiède.",
        "Farine de blé, œufs, beurre, crème, lait, sucre, levure, sel.",
        ["gluten", "lait", "oeufs"], ["Fait maison"],
        "tarte-au-sucre", "Benoît Prieur", "CC0",
        "File:Une galette de Pérouges (tarte au sucre) en avril 2021.jpg",
        featured=True,
    ),
    _p(
        "Éclair au chocolat", "Pâtisseries", 330, "pour 1 personne",
        "Pâte à choux, crème pâtissière au chocolat noir et glaçage brillant.",
        "Pâte à choux (eau, beurre, farine de blé, œufs, sel), crème pâtissière (lait, œufs, "
        "sucre, amidon de maïs, chocolat noir), glaçage au chocolat (lécithine de soja).",
        ["gluten", "lait", "oeufs", "soja"], ["Fait maison"],
        "eclair-au-chocolat", "Marawder", "CC BY 2.0",
        "File:Éclairs au chocolat (13190996733).jpg",
    ),
    _p(
        "Tarte aux pommes", "Pâtisseries", 360, "1 part",
        "Des tranches de pommes disposées en rosace sur une pâte sablée et une fine couche "
        "de compote.",
        "Pâte sablée (farine de blé, beurre, sucre, œufs), pommes, compote de pommes, sucre.",
        ["gluten", "lait", "oeufs"], ["De saison", "Fait maison"],
        "tarte-aux-pommes", "Ggetfunky Paris", "CC BY 2.0",
        "File:Tarte aux pommes, December 2012.jpg",
    ),
    _p(
        "Tarte au citron meringuée", "Pâtisseries", 380, "1 tartelette",
        "Une crème au citron bien acidulée sur un fond sablé, coiffée d'une meringue "
        "dorée au chalumeau.",
        "Pâte sablée (farine de blé, beurre, sucre, œufs), crème de citron (citrons, œufs, "
        "sucre, beurre), meringue (blancs d'œufs, sucre).",
        ["gluten", "lait", "oeufs"], ["Nouveau"],
        "tarte-au-citron-meringuee", "Gzen92", "CC BY-SA 4.0", "File:Tarte au citron (1).jpg",
    ),
    # ------------------------------------------------------------------ Salé
    _p(
        "Quiche lorraine", "Salé", 390, "1 part",
        "Lardons fumés, œufs et crème dans une pâte brisée. Servie tiède, avec une salade.",
        "Pâte brisée (farine de blé, beurre, eau, sel), lardons fumés, œufs, crème, lait, "
        "noix de muscade, sel, poivre.",
        ["gluten", "lait", "oeufs"], ["Fait maison"],
        "quiche-lorraine", "Arnaud 25", "CC0", "File:Quiche lorraine 04.jpg",
    ),
    _p(
        "Croque-monsieur", "Salé", 420, "1 pièce",
        "Pain de mie, jambon blanc, béchamel et emmental gratiné. À réchauffer au four.",
        "Pain de mie (farine de blé, eau, beurre, sucre, levure, sel), jambon blanc, "
        "béchamel (lait, beurre, farine de blé), emmental.",
        ["gluten", "lait"], ["Fait maison"],
        "croque-monsieur", "Arnaud 25", "CC0", "File:Croque-monsieur 01.jpg",
    ),
    _p(
        "Sandwich jambon-beurre", "Salé", 450, "1 sandwich",
        "Une demi-baguette tradition, du jambon blanc et une belle couche de beurre doux. "
        "Préparé à la commande.",
        "Baguette tradition (farine de blé, eau, sel, levure), jambon blanc, beurre doux.",
        ["gluten", "lait"], [],
        "sandwich-jambon-beurre", "Nat", "CC BY-SA 4.0", "File:Sandwich jambon-beurre.jpg",
    ),
    _p(
        "Pissaladière", "Salé", 360, "1 part",
        "Une pâte à pain fine couverte d'oignons fondants, d'anchois et d'olives noires, "
        "à la façon niçoise.",
        "Farine de blé, eau, huile d'olive, levure, sel, oignons, anchois, olives noires, "
        "herbes de Provence.",
        ["gluten", "poissons"], ["Fait maison"],
        "pissaladiere", "Cdg83", "CC BY-SA 4.0", "File:Pissaladière.jpg",
    ),
]
