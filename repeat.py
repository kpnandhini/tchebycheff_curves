import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from scipy.interpolate import make_interp_spline
from scipy.optimize import root_scalar
from matplotlib.patches import Rectangle

# --- Load offsets file ---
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

# --- Waterlines and station setup ---
tchebychev_coords = np.array([
    -0.9331, -0.7113, -0.6333, -0.3667, -0.2887, -0.0669,
     0.0669,  0.2887,  0.3667,  0.6333,  0.7113,  0.9331
])
labels = ['6A', '5A', '4A', '3A', '2A', '1A', '1F', '2F', '3F', '4F', '5F', '6F']
waterlines = np.sort(np.unique(data_df['z'].values))
n_waterlines = len(waterlines)

# --- Calculate stations for each waterline ---
station_xs_per_wl = {}
for wl in waterlines:
    wl_data = data_df[data_df['z'] == wl]
    stations = np.sort(wl_data['x'].values)
    L = stations[-1] - stations[0]
    mid = (stations[-1] + stations[0]) / 2
    xs = mid + (L / 2) * tchebychev_coords
    station_xs_per_wl[wl] = xs

# --- Interpolate half-breadth at each station for each waterline ---
body_plan_data = {}
for wli, wl in enumerate(waterlines):
    wl_data = data_df[data_df['z'] == wl]
    stations = np.sort(wl_data['x'].values)
    half_breadths = wl_data.set_index('x').loc[stations]['y'].values
    for si, label in enumerate(labels):
        station_x = station_xs_per_wl[wl][si]
        y_val = np.interp(station_x, stations, half_breadths)
        body_plan_data[(label, wli)] = y_val

# --- Select waterline to analyze ---
print("\nAvailable waterlines (z-values):")
for idx, z in enumerate(waterlines):
    print(f"{idx + 1}: {z:.3f}")
while True:
    try:
        selection = int(input(f"\nSelect which waterline to analyze (1-{len(waterlines)}): "))
        if 1 <= selection <= len(waterlines):
            intersection_z = waterlines[selection - 1]
            print(f"Using waterline z = {intersection_z:.3f}")
            break
        else:
            print(f"Please enter a number from 1 to {len(waterlines)}")
    except Exception:
        print("Invalid input! Type a whole number.")

# --- Calculate lwl_length and breadth ---
wl_data = data_df[data_df['z'] == intersection_z]
lwl_length = wl_data['x'].max() - wl_data['x'].min()
breadth = 2 * wl_data['y'].abs().max()

# --- Prompt for block coefficient and compute displacement ---
while True:
    try:
        block_coefficient = float(input("\nEnter the block coefficient of the vessel: "))
        break
    except ValueError:
        print("Invalid input. Please enter a numeric value.")
displacement = lwl_length * intersection_z * breadth * block_coefficient
print(f"\nVessel Displacement at waterline z={intersection_z:.3f}: {displacement:.3f} cubic meters")

# --- Get ship boundaries for waterline drawing ---
z_min = data_df['z'].min()  # keel
z_max = data_df['z'].max()  # deck
y_min = data_df['y'].min()
y_max = data_df['y'].max()

# --- Define heel angles ---
angles = [0, 5, 10, 15, 20, 30, 40, 50, 60, 70, 80, 90]

def calculate_a_b_values(body_plan_data, waterlines, labels, cf_y, cf_z, wl_angle_deg):
    a_list = []
    b_list = []
    wl_angle_rad = np.radians(wl_angle_deg)
    tan_angle = np.tan(wl_angle_rad) if abs(wl_angle_deg - 90) > 0.01 else np.inf

    for si, label in enumerate(labels):
        y_curve = np.array([body_plan_data[(label, wli)] for wli in range(len(waterlines))], dtype=float)
        z_curve = waterlines.astype(float)

        # Try cubic spline, fallback to linear if fails
        try:
            spline = make_interp_spline(z_curve, y_curve, k=3)
        except Exception:
            spline = lambda z: np.interp(z, z_curve, y_curve)

        z_dense = np.linspace(waterlines.min(), waterlines.max(), 1000)
        y_dense = spline(z_dense)

        intersections = []

        if abs(wl_angle_deg - 90) < 0.01:  # Vertical line
            for mirrored in [1, -1]:
                y_curve_side = y_dense * mirrored
                for i in range(len(y_curve_side) - 1):
                    if (y_curve_side[i] - cf_y) * (y_curve_side[i+1] - cf_y) <= 0:
                        t = (cf_y - y_curve_side[i]) / (y_curve_side[i+1] - y_curve_side[i])
                        inter_z = z_dense[i] + t * (z_dense[i+1] - z_dense[i])
                        inter_y = cf_y
                        intersections.append((inter_y, inter_z))
        else:
            for mirrored in [1, -1]:
                y_curve_side = y_dense * mirrored
                # Waterline equation: z = cf_z + tan_angle * (y - cf_y)
                for i in range(len(y_curve_side) - 1):
                    z1 = z_dense[i]
                    z2 = z_dense[i+1]
                    y1 = y_curve_side[i]
                    y2 = y_curve_side[i+1]
                    # Find intersection of line segment with waterline
                    # Solve: z = cf_z + tan_angle * (y - cf_y)
                    # Rearranged: z - tan_angle * y = cf_z - tan_angle * cf_y
                    # For segment: (z1, y1) to (z2, y2)
                    # Parametric: z = z1 + t*(z2-z1), y = y1 + t*(y2-y1)
                    # Plug in: z1 + t*(z2-z1) - tan_angle*(y1 + t*(y2-y1)) = cf_z - tan_angle*cf_y
                    # Solve for t
                    denom = (z2 - z1) - tan_angle * (y2 - y1)
                    if abs(denom) > 1e-10:
                        t = (cf_z - tan_angle * cf_y - z1 + tan_angle * y1) / denom
                        if 0 <= t <= 1:
                            inter_y = y1 + t * (y2 - y1)
                            inter_z = z1 + t * (z2 - z1)
                            intersections.append((inter_y, inter_z))

        intersections = sorted(intersections, key=lambda x: x[0])

        if len(intersections) == 0:
            a_list.append(np.nan)
            b_list.append(np.nan)
            continue

        def distance_along_waterline(inter_y, inter_z):
            if abs(wl_angle_deg - 90) < 0.01:
                return inter_z - cf_z
            else:
                dy = inter_y - cf_y
                dz = inter_z - cf_z
                return np.sqrt(dy**2 + dz**2) * np.sign(dy)

        distances = [distance_along_waterline(iy, iz) for iy, iz in intersections]

        if len(intersections) == 2:
            dist0, dist1 = distances
            if dist0 * dist1 < 0:
                a_val = max(dist0, dist1)
                b_val = abs(min(dist0, dist1))
            else:
                if dist0 < 0 and dist1 < 0:
                    a_val = dist1
                    b_val = dist0
                else:
                    a_val = dist0
                    b_val = dist1
        else:
            a_val = b_val = np.nan

        a_list.append(a_val)
        b_list.append(b_val)

    return a_list, b_list

def calculate_yf_and_bm(a_list, b_list, lwl_length, displacement):
    valid_pairs = [(a, b) for a, b in zip(a_list, b_list) if not (np.isnan(a) or np.isnan(b))]
    if len(valid_pairs) == 0:
        return np.nan, np.nan, {}

    a_arr = np.array([pair[0] for pair in valid_pairs])
    b_arr = np.array([pair[1] for pair in valid_pairs])

    I = np.sum(a_arr + b_arr)
    II = np.sum(a_arr**2 - b_arr**2)
    III = np.sum(a_arr**3 + b_arr**3)

    yf = II / (2 * I)
    Ix = (III / 3) * lwl_length / 12
    DL = lwl_length / 12
    Icorr = DL * I * (yf)**2
    Ix0 = Ix - Icorr
    BM = Ix0 / displacement

    calculations = {
        'I': I,
        'II': II,
        'III': III,
        'yf': yf,
        'Ix': Ix,
        'Icorr': Icorr,
        'Ix0': Ix0,
        'BM': BM
    }

    return yf, BM, calculations

def draw_waterlines(angles, body_plan_data, waterlines, labels, z_min, z_max, y_max, cf0_y, cf0_z, displacement, lwl_length):
    fig, ax = plt.subplots(figsize=(16, 12))

    # Plot body plan curves
    base_colors = plt.get_cmap('tab20')
    for si, label in enumerate(labels):
        y_curve = np.array([body_plan_data[(label, wli)] for wli in range(len(waterlines))], dtype=float)
        z_curve = waterlines.astype(float)
        try:
            spline = make_interp_spline(z_curve, y_curve, k=3)
            z_dense = np.linspace(waterlines.min(), waterlines.max(), 500)
            y_dense = spline(z_dense)
            ax.plot(y_dense, z_dense, color=base_colors(si % 20), linewidth=1.5, label=label, alpha=0.6)
            ax.plot(-y_dense, z_dense, color=base_colors(si % 20), linewidth=1.5, alpha=0.6)
        except Exception:
            continue

    cf_current = {'y': cf0_y, 'z': cf0_z}
    wl_current_angle = 0

    wl_colors = plt.cm.rainbow(np.linspace(0, 1, len(angles)))

    for idx, angle in enumerate(angles):
        print(f"\n--- Processing heel angle: {angle}° ---")

        aux_angle = wl_current_angle + angle
        a_list, b_list = calculate_a_b_values(body_plan_data, waterlines, labels, cf_current['y'], cf_current['z'], aux_angle)
        print(f"a values: {a_list}")
        print(f"b values: {b_list}")

        yf, BM, calcs = calculate_yf_and_bm(a_list, b_list, lwl_length, displacement)
        print(f"yf = {yf:.4f}")
        print(f"BM = {BM:.4f}")
        print(f"Intermediate calculations: {calcs}")

        # Draw auxiliary waterline W'L'
        aux_rad = np.radians(aux_angle)
        if abs(aux_angle - 90) < 0.1 or abs(aux_angle - 270) < 0.1:
            y_aux = cf_current['y']
            ax.axvline(y_aux, color='gray', linestyle=':', linewidth=1.5, alpha=0.7)
            ax.axvline(-y_aux, color='gray', linestyle=':', linewidth=1.5, alpha=0.7)
        else:
            y_range = np.linspace(-y_max * 1.5, y_max * 1.5, 100)
            z_aux = cf_current['z'] + np.tan(aux_rad) * (y_range - cf_current['y'])
            ax.plot(y_range, z_aux, color='gray', linestyle=':', linewidth=1.5, alpha=0.7, label=f"W{idx}'L{idx}' (aux {aux_angle:.1f}°)")

        if np.isnan(yf):
            yf = 0

        shift_distance = yf / 2
        perp_angle = aux_rad - np.pi/2
        cf_new_y = cf_current['y'] + shift_distance * np.cos(perp_angle)
        cf_new_z = cf_current['z'] + shift_distance * np.sin(perp_angle)

        if abs(aux_angle - 90) < 0.1 or abs(aux_angle - 270) < 0.1:
            ax.axvline(cf_new_y, color=wl_colors[idx], linestyle='-', linewidth=2, label=f"W{idx}L{idx} ({aux_angle:.1f}°)")
            ax.axvline(-cf_new_y, color=wl_colors[idx], linestyle='-', linewidth=2)
        else:
            z_final = cf_new_z + np.tan(aux_rad) * (y_range - cf_new_y)
            ax.plot(y_range, z_final, color=wl_colors[idx], linestyle='-', linewidth=2, label=f"W{idx}L{idx} ({aux_angle:.1f}°)")

        ax.plot(cf_new_y, cf_new_z, 'o', color=wl_colors[idx], markersize=8)
        ax.plot(-cf_new_y, cf_new_z, 'o', color=wl_colors[idx], markersize=8)

        cf_current = {'y': cf_new_y, 'z': cf_new_z}
        wl_current_angle = aux_angle

        if aux_angle >= 90:
            break

    ax.set_xlabel('Half-breadth (y)', fontsize=12)
    ax.set_ylabel('Height (z)', fontsize=12)
    ax.set_title('Body Plan with Heeling Waterlines', fontsize=14)
    ax.legend(bbox_to_anchor=(1.05, 1), loc='upper left', fontsize=8)
    ax.grid(True, alpha=0.3)
    ax.set_aspect('equal')
    plt.tight_layout()
    plt.show()

# Initial center of flotation (at centerline and selected waterline)
cf0_y = 0.0
cf0_z = intersection_z

# Draw all waterlines for the heel angles
draw_waterlines(angles, body_plan_data, waterlines, labels, z_min, z_max, y_max, cf0_y, cf0_z, displacement, lwl_length)

print("\n=== Process Complete ===")
