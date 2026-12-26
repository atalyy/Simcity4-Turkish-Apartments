"""Envelope co-ordinates in Blender metres after the BAT vertical correction."""
# Tight building-only LOD: main volume, eaves/roof, front bay/balconies, and roof fixtures.
# Courtyard ground, fences, shrubs, and cars are provided natively by the SC4Lot (not baked into the sprite).
LOD_BOXES = (
    ((-9.42, -10.85, 0), (9.43, 9.13, 19.66)),
    ((-9.42, -9.17, 19.66), (9.41, 8.97, 23.36)),
    ((-8.56, -9.83, 19.66), (-1.60, -9.16, 21.48)),
    ((-3.74, -2.71, 23.36), (4.20, 1.86, 24.07)),
)
LOD_MIN = tuple(min(lo[i] for lo, _ in LOD_BOXES) for i in range(3))
LOD_MAX = tuple(max(hi[i] for _, hi in LOD_BOXES) for i in range(3))
