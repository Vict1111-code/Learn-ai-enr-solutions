import numpy as np

def add_vat(prices, rate=0.075):
    return np.round(np.asarray(prices, dtype="float64") * (1 + rate))
    raise NotImplementedError
