import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from scipy.interpolate import splrep, splev, make_interp_spline

# --- 1. Load and parse data ---
df = pd.read_excel('offset table - Copy.xlsx', sheet_name='Sheet1', header=None)
data = []
for row in df.values:
    for cell in row:
        if isinstance(cell, str):
            parts = cell.split(',')
            if len(parts) == 3:
                x, y, z = map(float, parts)
                data.append({'x': x, 'y': y, 'z': z})
data_df = pd.DataFrame(data)

# --- 2. Tchebychev coordinates and labels ---
tchebychev_coords = np.array([
    -0.9331, -0.7113, -0.6333, -0.3667, -0.2887, -0.0669,
     0.0669,  0.2887,  0.3667,  0.6333,  0.7113,  0.9331
])
labels = ['6A', '5A', '4A', '3A', '2A', '1A', '1F', '2F', '3F', '4F', '5F', '6F']

waterlines = np.sort(data_df['z'].unique())
n_waterlines = len(waterlines)

# --- 3. Calculate station lines for each waterline ---
station_xs_per_wl = {}
for wl in waterlines:
    wl_data = data_df[data_df['z'] == wl]
    stations = np.sort(wl_data['x'].values)
    L = stations[-1] - stations[0]
    mid = (stations[-1] + stations[0]) / 2
    xs = mid + (L/2)*tchebychev_coords
    station_xs_per_wl[wl] = xs

# --- 4. For each station and each waterline, interpolate half-breadth ---
body_plan_data = {}
for wli, wl in enumerate(waterlines):
    wl_data = data_df[data_df['z'] == wl]
    stations = np.sort(wl_data['x'].values)
    half_breadths = wl_data.set_index('x').loc[stations]['y'].values
    tck = splrep(stations, half_breadths, s=0)
    for si, label in enumerate(labels):
        station_x = station_xs_per_wl[wl][si]
        y_val = splev(station_x, tck)
        body_plan_data[(label, wli)] = y_val

# --- 5. Plot with same color for mirrored stations and the origin station ---
fig, ax = plt.subplots(figsize=(14, 10))

# Create a colormap with 6 distinct colors for mirrored pairs and 1 for the origin
from matplotlib.cm import get_cmap
base_colors = get_cmap('tab10')  # 10-cycle colormap

# Map station indices to color:
# (6A,6F), (5A,5F), (4A,4F), (3A,3F), (2A,2F), (1A,1F)
mirror_pairs = [
    (0, 11),  # 6A - 6F
    (1, 10),  # 5A - 5F
    (2, 9),   # 4A - 4F
    (3, 8),   # 3A - 3F
    (4, 7),   # 2A - 2F
    (5, 6),   # 1A - 1F (origin stations)
]

for pair_idx, (i1, i2) in enumerate(mirror_pairs):
    color = base_colors(pair_idx if pair_idx < 6 else 0)
    for si in [i1, i2]:
        label = labels[si]
        # Collect half-breadths for this station at all waterlines
        halfbreadths_for_station = []
        for wli in range(n_waterlines):
            halfbreadths_for_station.append(body_plan_data[(label, wli)])
        halfbreadths_for_station = np.array(halfbreadths_for_station)
        z_dense = np.linspace(waterlines.min(), waterlines.max(), 300)
        spline = make_interp_spline(waterlines, halfbreadths_for_station, k=3)
        hb_dense = spline(z_dense)

        # Starboard (right, y>0)
        ax.plot(hb_dense, z_dense, color=color, linewidth=1.5)
        # Port (left, y<0), same color
        ax.plot(-hb_dense, z_dense, color=color, linewidth=1.5)
        
        # Label only one side for each pair (starboard side at max half-breadth)
        if si == i1: # Only do for one in the pair (to not duplicate)
            # Label both starboard and port at the top of the curve
            ax.text(hb_dense[-1], z_dense[-1], f'{label}', color=color, fontsize=12, ha='left', va='bottom')
            ax.text(-hb_dense[-1], z_dense[-1], f'{labels[i2]}', color=color, fontsize=12, ha='right', va='bottom')

ax.set_xlabel('Half-breadth (y)')
ax.set_ylabel('Waterline (z)')
ax.set_title('Tchebychev Body Plan (Mirrored & Origin Stations Colored and Labeled)')
ax.grid(True)
ax.set_aspect('equal', 'box')
plt.show()

