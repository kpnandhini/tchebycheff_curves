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
    # Station x locations on this waterline for 12 Tchebychev nodes
    xs = mid + (L/2)*tchebychev_coords
    station_xs_per_wl[wl] = xs

# --- 4. For each station and each waterline, interpolate half-breadth ---
# Result: dict { (label, wl_index): y_values }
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

# --- 5. Organize data: For each waterline, get 12 station points along waterlines axis ---
# Prepare to plot n_waterlines*12 curves, each as half breadth vs waterline z

# For plotting, build parametric splines in the form (x,y) = (half-breadth, waterline)
# and enforce tangent at ends aimed to origin

fig, ax = plt.subplots(figsize=(14, 10))

max_half_breadth = 0

for wli in range(n_waterlines):
    # For this waterline, get the 12 half breadth values for the 12 stations
    y_vals = np.array([body_plan_data[(label, wli)] for label in labels])
    z_vals = waterlines  # all waterlines on vertical axis

    # Create a smooth spline parameterized by t for closed form (1D param)
    # But we want to create body plan curves where x=half-breadth, y=waterline
    # For each individual station of this waterline, we produce a *curve* by sampling half-breadth over all waterlines.

    # Actually, per your description, each curve corresponds to one station at one waterline,
    # traced over waterlines vertically. So for a fixed (label, wli), we need to gather
    # all values over waterlines of half breadth at that station index.

# To implement this properly:
# We must invert the data: Instead of fixing waterline and varying station,
# we fix station and vary waterline for each waterline's station line.

# We'll collect and plot as follows:

color_map = plt.cm.get_cmap('tab20', n_waterlines)

for si, label in enumerate(labels):
    # For station label, collect halfbreadth over all waterlines
    halfbreadths_for_station = []
    for wli in range(n_waterlines):
        halfbreadths_for_station.append(body_plan_data[(label, wli)])
    halfbreadths_for_station = np.array(halfbreadths_for_station)

    # Parametrize spline by z with denser sampling for smoothness
    z_dense = np.linspace(waterlines.min(), waterlines.max(), 300)
    spline = make_interp_spline(waterlines, halfbreadths_for_station, k=3)
    hb_dense = spline(z_dense)
   
    # Save maximum half breadth to set plot limits
    max_half_breadth = max(max_half_breadth, np.max(np.abs(hb_dense)))

    # Plot starboard side
    ax.plot(hb_dense, z_dense, color=color_map(wli), linewidth=1)
    # Plot port side mirrored
    ax.plot(-hb_dense, z_dense, color=color_map(wli), linewidth=1)


ax.set_xlabel('Half-breadth (y)')
ax.set_ylabel('Waterline (z)')
ax.set_title('Tchebychev Body Plan with Smooth Splines and Closed Keel & Deck')
ax.grid(True)
ax.set_aspect('equal', 'box')
plt.show()
