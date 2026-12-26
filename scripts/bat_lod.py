"""Envelope co-ordinates in Blender metres after the BAT vertical correction."""
# The building, eaves/roof, high roof fixtures and two low courtyard volumes.
LOD_BOXES = (
    ((-9.42,-10.36,0),(9.43,9.13,19.66)),
    ((-9.42,-9.17,19.66),(9.41,8.97,23.36)),
    ((-8.56,-9.83,19.66),(-1.60,-9.16,21.48)),
    ((-3.74,-2.71,23.36),(4.20,1.86,24.07)),
    ((-13.05,-15.46,0),(8.02,-10.36,1.57)),
    ((8.02,-15.46,0),(13.17,-1.36,1.78)),
)
LOD_MIN = tuple(min(lo[i] for lo,_ in LOD_BOXES) for i in range(3))
LOD_MAX = tuple(max(hi[i] for _,hi in LOD_BOXES) for i in range(3))
