from .base import rounds


def solve(p):
    """Każdy sensor zdolny do pracy pozostaje włączony."""
    return rounds(p, lambda problem, alive, energy: alive)
