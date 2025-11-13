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

# Chebyshev station coordinates and corresponding names
cheb_coords = np.array([
    -0.9331, -0.7113, -0.6333, -0.3667, -0.2887, -0.0669,
     0.0669,  0.2887,  0.3667,  0.6333,  0.7113,  0.9331
])
section_names = [f'{i}A' for i in range(6, 0, -1)] + [f'{i}F' for i in range(1, 7)]

# Assume data_df is built as in your half-breadth code; waterlines sorted
waterlines = sorted(data_df['z'].unique())

# Prepare spline objects for each waterline for quick lookup
splines = {}
wl_bounds = {}
for wl in waterlines:
    wl_pts = data_df[data_df['z'] == wl]
    xs = wl_pts['x'].values
    ys = wl_pts['y'].values
    idx = np.argsort(xs)
    xs = xs[idx]
    ys = ys[idx]
    splines[wl] = splrep(xs, ys, s=0)
    wl_bounds[wl] = (xs.min(), xs.max())

# Outer loop: for each waterline (for plotting Chebyshev verticals)
plt.figure(figsize=(10, 10))
for wl in waterlines:
    x_min, x_max = wl_bounds[wl]
    L = x_max - x_min
    mid = (x_max + x_min) / 2.0
    cheb_xs = mid + (L/2) * cheb_coords
    for sec_idx, cx in enumerate(cheb_xs):
        sec_label = section_names[sec_idx]
        section_points = []
        for wl1 in waterlines:
            xline = np.clip(cx, x_min, x_max)
            y_val = splev(xline, splines[wl1])
            section_points.append((y_val, wl1))
        xs, wls = zip(*section_points)
        # Spline-fit in WL for a smooth curve
        tck = splrep(wls, xs, s=0)  # fit to (wls, xs)
        wls_smooth = np.linspace(min(wls), max(wls), 200)
        xs_smooth = splev(wls_smooth, tck)
        # Plot main section curve with label
        plt.plot(xs_smooth, wls_smooth, label=f'{wl}-{sec_label}', zorder=2)
        # Mirror it (no label)
        plt.plot(-np.array(xs_smooth), wls_smooth, color=plt.gca().lines[-1].get_color(), zorder=1)


# Build and plot body plan sections
plt.xlabel('Half-Breadth (mirrored for full hull)')
plt.ylabel('Waterline (WL)')
plt.title('Chebyshev Body Plan Sections')
plt.legend(loc='lower left', fontsize=2.7)
plt.grid(True)
plt.show()

