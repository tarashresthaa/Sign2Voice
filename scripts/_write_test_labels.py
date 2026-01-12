import os
import numpy as np

os.makedirs('data/test_metrics', exist_ok=True)
y_true = np.array(['A','B','C','A','B'])
y_pred = np.array(['A','B','A','A','C'])
np.save('data/test_metrics/y_true.npy', y_true)
np.save('data/test_metrics/y_pred.npy', y_pred)
print('Wrote test labels to data/test_metrics/')
