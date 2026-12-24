import numpy as np


def summarize_weights(weights):
  arr = np.asarray(weights, dtype=float)

  # Boolean mask: valid readings are not NaN and strictly greater than 0
  valid_mask = (~np.isnan(arr)) & (arr > 0)

  valid_count = int(np.sum(valid_mask))
  rejected_count = int(arr.size - valid_count)

  if valid_count == 0:
    mean_val = float("nan")
  else:
    mean_val = float(np.mean(arr[valid_mask]))

  return {
      "valid": valid_count,
      "rejected": rejected_count,
      "mean": mean_val,
  }
