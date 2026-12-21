"""Independent scalar control for ordered_reversal.signal."""
import math
from ordered_reversal import np, signal


def midrank(values):
    ordered = sorted(values)
    return [ordered.index(x) + (ordered.count(x)-1)/2 for x in values]


def check():
    rng = np.random.default_rng(718)
    o, c = rng.integers(88, 110, (2, 64, 232))
    vol = rng.integers(1, 8, 64)
    for lag, actual in enumerate(signal(o, c, vol)):
        rows = []
        for a, b, v in zip(o, c, vol):
            up = {i for i in range(1,232) if a[i] > b[i-1]}
            down = {i for i in range(1,232) if b[i-lag] < a[i-lag]}
            def score(events):
                return sum(10 if i >= 211 else -1 for i in events)
            gap = sum(math.log(a[i]**2 / (b[i-1]*b[i])) for i in range(211,232))
            rows.append((b[-1]/b[-22], v, gap, score(up), score(down), score(up & down)))
        matrix = np.array(list(map(midrank, zip(*rows)))).T
        x = np.column_stack((np.ones(len(o)), matrix[:, :-1]))
        y = matrix[:, -1]
        residual = y - x @ np.linalg.pinv(x) @ y
        np.testing.assert_allclose(actual, residual / np.linalg.norm(residual), atol=1e-10)


if __name__ == '__main__':
    check()
    print('Both orderings passed')
