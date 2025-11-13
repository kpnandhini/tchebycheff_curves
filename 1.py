import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from scipy.interpolate import splrep, splev

# Load and parse your data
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

# Tchebychev nodes
tchebychev_nodes = np.array([-0.9331, -0.7113, -0.6333, -0.3667, -0.2887,
                            -0.0669, 0.0669, 0.2887, 0.3667, 0.6333, 0.7113, 0.9331])

# Filter for desired waterline z=11.6
wl = 11.6
wl_data = data_df[data_df['z'] == wl].copy()

# Sort by station x for proper interpolation
stations = np.sort(wl_data['x'].values)
half_breadths = wl_data.set_index('x').loc[stations]['y'].values

# Calculate length and midpoint of waterline
L = stations[-1] - stations[0]
x_mid = (stations[-1] + stations[0]) / 2

# Calculate Tchebychev vertical line x-positions
t_x_lines = x_mid + (L / 2) * tchebychev_nodes

# Spline interpolation of the waterline curve
tck = splrep(stations, half_breadths, s=0)

# Evaluate the y-values at Tchebychev vertical lines
interp_y_at_t = splev(t_x_lines, tck)

# Plotting the vertical lines on half-breadth plan to visualize intersections
plt.figure(figsize=(10, 6))
# Plot the waterline curve
plt.plot(stations, half_breadths, label=f'Waterline z={wl}')
plt.scatter(stations, half_breadths)

# Plot vertical Tchebychev lines and intersection points
for x_line, y_val in zip(t_x_lines, interp_y_at_t):
    plt.axvline(x=x_line, color='gray', linestyle='--', alpha=0.7)
    plt.scatter(x_line, y_val, color='red')

plt.xlabel('Station (x)')
plt.ylabel('Half Breadth (y)')
plt.title(f'Waterline z={wl} with Tchebychev Vertical Lines and Intersections')
plt.legend()
plt.grid(True)
plt.show()

# Plot the Tchebychev body plan curve for waterline z=11.6 (intersections only)
plt.figure(figsize=(8, 6))
plt.plot(range(1, 13), interp_y_at_t, marker='o')
plt.title(f"Tchebychev Body Plan for Waterline z={wl}")
plt.xlabel('Tchebychev Node Index')
plt.ylabel('Half Breadth (y)')
plt.grid(True)
plt.show()
