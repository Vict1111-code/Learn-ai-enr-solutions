import numpy as np

def center_rows(a: np.ndarray) -> np.ndarray:
    """Subtract each row's mean from that row."""
    # a has shape (n, m); row_means has shape (n, 1)
    row_means = a.mean(axis=1, keepdims=True)
    return a - row_means

def convert_prices(prices: np.ndarray, rates: np.ndarray) -> np.ndarray:
    """Multiply (n,) prices by (k,) rates to produce an (n, k) grid."""
    # Reshape prices to (n, 1) and rates to (1, k) to force outer multiplication
    return prices[:, np.newaxis] * rates[np.newaxis, :]

def pairwise_diff(x: np.ndarray) -> np.ndarray:
    """Compute (n, n) matrix where entry [i, j] = x[i] - x[j]."""
    # Column vector (n, 1) minus row vector (1, n) broadcasts to (n, n)
    return x[:, np.newaxis] - x[np.newaxis, :]
