import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from scipy.interpolate import splrep, splev

def fit_and_plot_poly_curve(x_points, y_points, num_points=50, color='k', label=None):
    degree = min(3, len(x_points) - 1)
    coef = np.polyfit(x_points, y_points, degree)
    x_fit = np.linspace(x_points.min(), x_points.max(), num_points)
    y_fit = np.polyval(coef, x_fit)
    plt.plot(x_fit, y_fit, color=color, linestyle='--', label=label)

# Load main offsets (x,y,z) from Sheet1
main_df = pd.read_excel('offset table.xlsx', sheet_name='Sheet1', header=None)
main_data = []
for row in main_df.values:
    for cell in row:
        if isinstance(cell, str):
            parts = cell.split(',')
            if len(parts) == 3:
                x, y, z = map(float, parts)
                main_data.append({'x': x, 'y': y, 'z': z})
main_data_df = pd.DataFrame(main_data)

# Load stern and stem offsets
stern_df = pd.read_excel('offset table.xlsx', sheet_name='STERN')
stem_df = pd.read_excel('offset table.xlsx', sheet_name='STEM')

plt.figure(figsize=(14, 7))
waterlines = sorted(main_data_df['z'].unique())

for wl in waterlines:
    wl_main = main_data_df[main_data_df['z'] == wl][['x', 'y']]
    
    stations = wl_main['x'].values
    half_breadths = wl_main['y'].values
    
    sorted_idx = np.argsort(stations)
    stations = stations[sorted_idx]
    half_breadths = half_breadths[sorted_idx]
    
    if len(stations) < 3:
        # Not enough points for spline, just plot points
        plt.scatter(stations, half_breadths, label=f'WL z={wl} (points only)')
        continue
    
    # Spline fit and plot
    tck = splrep(stations, half_breadths, s=0)
    x_smooth = np.linspace(stations.min(), stations.max(), 200)
    y_smooth = splev(x_smooth, tck)
    plt.plot(x_smooth, y_smooth, label=f'WL z={wl} spline')
    plt.scatter(stations, half_breadths)
    
    # Stern join: quadratic/cubic line from stern offset to start of spline
    stern_row = stern_df[stern_df.iloc[:, 0] == wl]
    if not stern_row.empty:
        stern_x = stern_row.iloc[0, 1]
        stern_y = 0.0  # force y=0 for stern
        x_points = np.array([stern_x, x_smooth[0]])
        y_points = np.array([stern_y, y_smooth[0]])
        # Add midpoint to fit curve better
        mid_x = (stern_x + x_smooth[0]) / 2
        mid_y = (stern_y + y_smooth[0]) / 2
        x_points = np.insert(x_points, 1, mid_x)
        y_points = np.insert(y_points, 1, mid_y)
        fit_and_plot_poly_curve(x_points, y_points, color='green', label=f'WL z={wl} stern join')
    
    # Stem join: quadratic/cubic line from end of spline to stem offset
    stem_row = stem_df[stem_df.iloc[:, 0] == wl]
    if not stem_row.empty:
        stem_x = stem_row.iloc[0, 1]
        stem_y = 0.0  # force y=0 for stem
        x_points = np.array([x_smooth[-1], stem_x])
        y_points = np.array([y_smooth[-1], stem_y])
        mid_x = (x_smooth[-1] + stem_x) / 2
        mid_y = (y_smooth[-1] + stem_y) / 2
        x_points = np.insert(x_points, 1, mid_x)
        y_points = np.insert(y_points, 1, mid_y)
        fit_and_plot_poly_curve(x_points, y_points, color='red', label=f'WL z={wl} stem join')

plt.xlabel('Station (x)')
plt.ylabel('Half Breadth (y)')
plt.title('Half-Breadth Plan: Spline plus Quadratic/Cubic Stem & Stern Joins')
plt.legend(ncol=2)
plt.grid(True)
plt.show()
