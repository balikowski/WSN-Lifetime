"""Jedna maska bitowa na czujnik, POI lub środki 100 × 100 komórek pomiarowych."""
from math import sqrt, ceil, floor

N = 100


def footprint(grid, sensor, pois=()):
    if pois:
        return sum(1 << i for i,(x,y) in enumerate(pois)
                   if (x-sensor.x)**2 + (y-sensor.y)**2 <= sensor.radius**2)
    dx, dy = grid.width / N, grid.height / N
    mask = 0
    for row in range(N):
        square = sensor.radius**2 - ((row + 0.5)*dy - sensor.y)**2
        if square < 0:
            continue
        half = sqrt(square)
        lo = max(0, ceil((sensor.x-half)/dx - 0.5 - 1e-10))
        hi = min(N-1, floor((sensor.x+half)/dx - 0.5 + 1e-10))
        if hi >= lo:
            mask |= ((1 << (hi-lo+1))-1) << (row*N+lo)
    return mask


def covered_points(masks, active):
    union = 0
    for name in active:
        union |= masks[name]
    return union.bit_count()
