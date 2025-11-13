import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from scipy.interpolate import splrep, splev

# Read excel sheet
df = pd.read_excel('offset table - Copy.xlsx', sheet_name='Sheet1', header=None)  # Use your actual file name

# Parse every cell into a list of dicts
data = []
for row in df.values:
    for cell in row:
        if isinstance(cell, str):
            parts = cell.split(',')
            if len(parts) == 3:
                x, y, z = map(float, parts)
                data.append({'x': x, 'y': y, 'z': z})

data_df = pd.DataFrame(data)

# Prepare plotting as before
waterlines = sorted(data_df['z'].unique())
plt.figure(figsize=(10, 6))
for wl in waterlines:
    wl_data = data_df[data_df['z'] == wl]
    stations = wl_data['x'].values
    half_breadths = wl_data['y'].values
    sorted_idx = np.argsort(stations)
    stations = stations[sorted_idx]
    half_breadths = half_breadths[sorted_idx]
    tck = splrep(stations, half_breadths)
    stations_smooth = np.linspace(stations.min(), stations.max(), 100)
    half_breadth_smooth = splev(stations_smooth, tck)
    plt.plot(stations_smooth, half_breadth_smooth, label=f'z={wl}')
    plt.scatter(stations, half_breadths)
plt.xlabel('Station (x)')
plt.ylabel('Half Breadth (y)')
plt.title('Half-Breadth Plan for Ship')
plt.legend()
plt.grid(True)
plt.show()

