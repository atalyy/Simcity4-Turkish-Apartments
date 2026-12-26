"""Original building designs. Dimensions are in metres; frontage is the lot's x-axis."""
from dataclasses import dataclass


@dataclass(frozen=True)
class Design:
    slug: str
    name: str
    style: str
    floors: int
    width: float
    depth: float
    lot: tuple
    columns: int
    facade: str
    roof: str
    plan: str
    balcony: str
    wealth: int
    stage: int
    residents: int
    shops: tuple = ()


DESIGNS = (
    Design("01-cinar", "Çınar Apartmanı", "1980s", 4, 11.8, 15.5, (1, 2), 3,
           "beige", "gable", "rectangle", "rail", 1, 3, 24),
    Design("02-guven", "Güven Apartmanı", "1980s", 5, 19, 17, (2, 2), 4,
           "yellow", "flat", "bay", "concrete", 1, 4, 42),
    Design("03-akasya", "Akasya Apartmanı", "1980s", 3, 15.6, 16.5, (2, 2), 3,
           "pink", "hip", "wing", "rail", 1, 3, 24),
    Design("04-yildiz", "Yıldız Apartmanı", "1990s", 5, 17.4, 17, (2, 2), 5,
           "cream", "hip", "bay", "enclosed", 2, 4, 42),
    Design("05-yalcin", "Yalçın Apartmanı", "1990s", 6, 19.5, 19.2, (2, 3), 4,
           "pink", "flat", "stepped", "concrete", 1, 5, 56),
    Design("06-gunes", "Güneş Apartmanı", "1990s", 5, 23.4, 17, (3, 2), 5,
           "yellow", "gable", "courtyard", "rail", 2, 4, 50),
    Design("07-ufuk", "Ufuk Apartmanı", "2000s", 8, 21, 19.5, (2, 3), 5,
           "grey", "flat", "stepped", "glazed", 2, 6, 78),
    Design("08-mimoza", "Mimoza Apartmanı", "2000s", 6, 18.5, 16.8, (2, 2), 4,
           "cream", "hip", "bay", "glazed", 2, 5, 54),
    Design("09-doruk", "Doruk Apartmanı", "2000s", 7, 25, 19, (3, 3), 6,
           "grey", "flat", "wing", "enclosed", 2, 6, 81),
    Design("10-firinli", "Fırınlı Apartman", "Shops", 4, 12.3, 16, (1, 2), 3,
           "cream", "gable", "rectangle", "rail", 1, 3, 21, ("FIRIN",)),
    Design("11-carsi", "Çarşı Apartmanı", "Shops", 6, 19, 18.4, (2, 2), 4,
           "beige", "flat", "bay", "enclosed", 1, 5, 50, ("BAKKAL", "ECZANE")),
    Design("12-meydan", "Meydan Apartmanı", "Shops", 5, 25, 18, (3, 2), 6,
           "yellow", "flat", "stepped", "concrete", 2, 5, 56, ("ECZANE", "FIRIN", "BAKKAL")),
    Design("13-ihlamur", "Ihlamur Apartmanı", "Garden", 3, 15, 13.5, (2, 3), 3,
           "pink", "hip", "wing", "rail", 2, 3, 24),
    Design("14-bahar", "Bahar Apartmanı", "Garden", 4, 19.4, 15.3, (3, 3), 4,
           "yellow", "gable", "courtyard", "enclosed", 2, 4, 32),
    Design("15-nergis", "Nergis Apartmanı", "Garden", 4, 21.6, 15.1, (3, 2), 5,
           "beige", "hip", "stepped", "glazed", 2, 4, 37),
)

COLORS = {
    "beige": (196, 174, 145), "yellow": (211, 181, 111), "pink": (199, 151, 150),
    "cream": (222, 211, 181), "grey": (157, 166, 169),
    "trim": (225, 221, 203), "concrete": (145, 139, 127), "stone": (104, 101, 96),
    "brick": (122, 79, 67), "tile": (147, 61, 47), "flat": (91, 91, 86),
    "steel": (51, 62, 64), "glass": (66, 101, 112), "glow": (121, 130, 124),
    "door": (71, 74, 67), "grass": (87, 117, 74), "foliage": (74, 116, 67),
    "bark": (99, 76, 54), "red": (144, 49, 47), "green": (44, 101, 70),
    "linen": (222, 209, 181), "blue": (61, 122, 162), "white": (240, 230, 206),
}
