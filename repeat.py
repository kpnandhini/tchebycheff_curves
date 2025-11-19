import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from scipy.interpolate import make_interp_spline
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
    """
    Calculate a and b values based on the detailed logic provided.
    
    Parameters:
    - body_plan_data: dictionary of body plan values
    - waterlines: array of waterline z-values
    - labels: list of station labels
    - cf_y: y-coordinate of center of flotation
    - cf_z: z-coordinate of center of flotation
    - wl_angle_deg: angle of the waterline in degrees
    
    Returns:
    - a_list: list of a values for each station
    - b_list: list of b values for each station
    """
    a_list = []
    b_list = []
    
    wl_angle_rad = np.radians(wl_angle_deg)
    
    for si, label in enumerate(labels):
        y_curve = np.array([body_plan_data[(label, wli)] for wli in range(len(waterlines))], dtype=float)
        z_curve = waterlines.astype(float)
        
        try:
            spline = make_interp_spline(z_curve, y_curve, k=3)
        except Exception as e:
            print(f"Skipping station {label}: spline could not be created.")
            a_list.append(np.nan)
            b_list.append(np.nan)
            continue
        
        # Create dense points for intersection finding
        z_dense = np.linspace(waterlines.min(), waterlines.max(), 1000)
        y_dense = spline(z_dense)
        
        # Find intersections with the heeled waterline
        # Waterline equation: for angle θ from horizontal
        # If parallel to y-axis (90 degrees), then y = cf_y
        # Otherwise: (z - cf_z) = tan(θ) * (y - cf_y)
        
        intersections = []
        
        if abs(wl_angle_deg - 90) < 0.01:  # Nearly vertical
            # Check both starboard and port
            for mirrored in [1, -1]:
                y_curve_side = y_dense * mirrored
                for i in range(len(y_curve_side) - 1):
                    if (y_curve_side[i] - cf_y) * (y_curve_side[i+1] - cf_y) <= 0:
                        # Interpolate to find exact intersection
                        t = (cf_y - y_curve_side[i]) / (y_curve_side[i+1] - y_curve_side[i])
                        inter_z = z_dense[i] + t * (z_dense[i+1] - z_dense[i])
                        inter_y = cf_y
                        intersections.append((inter_y, inter_z))
        else:
            # For non-vertical waterlines
            tan_angle = np.tan(wl_angle_rad)
            
            for mirrored in [1, -1]:
                y_curve_side = y_dense * mirrored
                
                # Calculate waterline z for each y point
                wl_z = cf_z + tan_angle * (y_curve_side - cf_y)
                
                # Find where curve intersects waterline
                diff = z_dense - wl_z
                
                for i in range(len(diff) - 1):
                    if diff[i] * diff[i+1] <= 0:
                        # Linear interpolation for intersection
                        t = abs(diff[i]) / (abs(diff[i]) + abs(diff[i+1]))
                        inter_y = y_curve_side[i] + t * (y_curve_side[i+1] - y_curve_side[i])
                        inter_z = z_dense[i] + t * (z_dense[i+1] - z_dense[i])
                        intersections.append((inter_y, inter_z))
        
        # Sort intersections by y-coordinate
        intersections = sorted(intersections, key=lambda x: x[0])
        
        if len(intersections) == 0:
            a_list.append(np.nan)
            b_list.append(np.nan)
            continue
        
        # Calculate distances along the waterline
        # Distance along waterline from CF to intersection point
        def distance_along_waterline(inter_y, inter_z):
            if abs(wl_angle_deg - 90) < 0.01:
                return inter_z - cf_z
            else:
                dy = inter_y - cf_y
                dz = inter_z - cf_z
                return np.sqrt(dy**2 + dz**2) * np.sign(dy)
        
        distances = [distance_along_waterline(iy, iz) for iy, iz in intersections]
        
        # Apply the detailed logic based on number of intersections
        if len(intersections) == 2:
            dist0, dist1 = distances
            
            # CASE 1a: CF inside curve (different directions)
            if dist0 * dist1 < 0:
                a_val = max(dist0, dist1)  # positive distance
                b_val = abs(min(dist0, dist1))  # make positive
            
            # CASE 1b: CF outside curve (same direction)
            else:
                if dist0 < 0 and dist1 < 0:  # CF to the right
                    a_val = dist1  # second (closer to CF) - negative
                    b_val = dist0  # first (farther) - positive magnitude but negative
                else:  # CF to the left
                    a_val = dist0  # second (farther)
                    b_val = dist1  # first (closer) - negative
        
        elif len(intersections) == 4:
            dist0, dist1, dist2, dist3 = distances
            
            # Separate into positive and negative direction groups
            neg_dists = [d for d in distances if d < 0]
            pos_dists = [d for d in distances if d > 0]
            
            # CASE 2a: CF outside (2 on each side)
            if len(neg_dists) == 2 and len(pos_dists) == 2:
                neg_dists = sorted(neg_dists)
                pos_dists = sorted(pos_dists)
                
                b1 = neg_dists[0]  # first in -ve direction (negative)
                a1 = pos_dists[1]  # second in +ve direction (positive)
                a2 = neg_dists[1]  # second in -ve direction (negative)
                b2 = pos_dists[0]  # first in +ve direction (positive)
                
                a_val = a1 + a2
                b_val = b1 + b2
            
            # CASE 2b: CF inside (3 on one side, 1 on other)
            elif len(pos_dists) == 3 and len(neg_dists) == 1:
                # 3 intersections in +ve direction
                pos_dists = sorted(pos_dists)
                a1 = pos_dists[0]  # first (negative value)
                b1 = pos_dists[1]  # second (negative value)
                a2 = pos_dists[2]  # third (positive value)
                b2 = abs(neg_dists[0])  # one in -ve direction (positive)
                
                a_val = -a1 + a2
                b_val = -b1 + b2
            
            elif len(neg_dists) == 3 and len(pos_dists) == 1:
                # 3 intersections in -ve direction
                neg_dists = sorted(neg_dists, reverse=True)  # sort descending
                a1 = pos_dists[0]  # one in +ve direction (positive)
                b1 = neg_dists[0]  # first in -ve (negative)
                a2 = neg_dists[1]  # second in -ve (negative)
                b2 = neg_dists[2]  # third in -ve (positive magnitude)
                
                a_val = a1 + a2
                b_val = b1 + b2
            else:
                a_val = b_val = np.nan
        else:
            a_val = b_val = np.nan
        
        a_list.append(a_val)
        b_list.append(b_val)
    
    return a_list, b_list



def calculate_yf_and_bm(a_list, b_list):
    """
    Calculate yf (transverse shift) and BM (metacentric radius) using the given formulas.
    
    Parameters:
    - a_list: list of a values
    - b_list: list of b values
    
    Returns:
    - yf: transverse shift of center of flotation
    - bm: metacentric radius
    - calculations dict with intermediate values
    """
    # Filter out nan values
    valid_pairs = [(a, b) for a, b in zip(a_list, b_list) if not (np.isnan(a) or np.isnan(b))]
    
    if len(valid_pairs) == 0:
        return np.nan, np.nan, {}
    
    a_arr = np.array([pair[0] for pair in valid_pairs])
    b_arr = np.array([pair[1] for pair in valid_pairs])
    
    # I = Σ(a + b)
    I = np.sum(a_arr + b_arr)
    
    # II = Σ(a² - b²)
    II = np.sum(a_arr**2 - b_arr**2)
    
    # III = Σ(a³ + b³)
    III = np.sum(a_arr**3 + b_arr**3)
    
    # IV = Yf = II / (2 * I)
    yf = II / (2 * I)
    
    # V = Ix = (III/3) * LEMMA
    selected_wl = waterlines[selection - 1]
    wl_data = data_df[data_df['z'] == selected_wl]
    x_positions = wl_data['x']
    lwl_length = x_positions.max() - x_positions.min()
    Ix = (III / 3) * lwl_length / 12

    DL = lwl_length / 12
    Icorr = DL * I * (yf)**2 
    Ix0 = Ix - Icorr

    wl_data = data_df[data_df['z'] == selected_wl]
    breadth = 2*wl_data['y'].abs().max()
    
    displacement = lwl_length * selected_wl * breadth * block_coefficient
    print(f"\nVessel Displacement at waterline z={selected_wl:.3f}: {displacement:.3f} cubic meters")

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


def draw_waterlines(angles, body_plan_data, waterlines, labels, z_min, z_max, y_max, cf0_y, cf0_z, displacement):
    """
    Draw waterlines for each heel angle with auxiliary and final waterlines.
    """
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
    
    # Initialize center of flotation
    cf_current = {'y': cf0_y, 'z': cf0_z}
    wl_current_angle = 0
    
    # Color maps for waterlines
    wl_colors = plt.cm.rainbow(np.linspace(0, 1, len(angles)))
    
    for idx, angle in enumerate(angles):
        print(f"\n--- Processing heel angle: {angle}° ---")
        
        # Draw auxiliary waterline W'L'
        aux_angle = wl_current_angle + angle
        
        # Calculate a, b for auxiliary waterline
        a_list, b_list = calculate_a_b_values(body_plan_data, waterlines, labels, 
                                              cf_current['y'], cf_current['z'], aux_angle)
        
        print(f"a values: {a_list}")
        print(f"b values: {b_list}")
        
        # Calculate yf and BM
        yf, BM, calcs = calculate_yf_and_bm(a_list, b_list)
        
        print(f"yf = {yf:.4f}")
        print(f"BM = {BM:.4f}")
        print(f"Intermediate calculations: {calcs}")
        
        # Draw auxiliary waterline
        aux_rad = np.radians(aux_angle)
        if abs(aux_angle - 90) < 0.1 or abs(aux_angle - 270) < 0.1:
            # Vertical line
            y_aux = cf_current['y']
            ax.axvline(y_aux, color='gray', linestyle=':', linewidth=1.5, alpha=0.7)
            ax.axvline(-y_aux, color='gray', linestyle=':', linewidth=1.5, alpha=0.7)
        else:
            # Angled line
            y_range = np.linspace(-y_max * 1.5, y_max * 1.5, 100)
            z_aux = cf_current['z'] + np.tan(aux_rad) * (y_range - cf_current['y'])
            ax.plot(y_range, z_aux, color='gray', linestyle=':', linewidth=1.5, alpha=0.7,
                   label=f"W{idx}'L{idx}' (aux {aux_angle:.1f}°)")
        
        # Calculate new waterline position (shift by yf/2)
        # The shift is perpendicular to the current waterline
        if np.isnan(yf):
            yf = 0
        
        shift_distance = yf / 2
        
        # Shift direction is perpendicular to auxiliary waterline
        # For waterline at angle θ, perpendicular direction is at θ - 90°
        perp_angle = aux_rad - np.pi/2
        
        cf_new_y = cf_current['y'] + shift_distance * np.cos(perp_angle)
        cf_new_z = cf_current['z'] + shift_distance * np.sin(perp_angle)
        
        # Draw final waterline W L through shifted position
        if abs(aux_angle - 90) < 0.1 or abs(aux_angle - 270) < 0.1:
            ax.axvline(cf_new_y, color=wl_colors[idx], linestyle='-', linewidth=2,
                      label=f"W{idx}L{idx} ({aux_angle:.1f}°)")
            ax.axvline(-cf_new_y, color=wl_colors[idx], linestyle='-', linewidth=2)
        else:
            z_final = cf_new_z + np.tan(aux_rad) * (y_range - cf_new_y)
            ax.plot(y_range, z_final, color=wl_colors[idx], linestyle='-', linewidth=2,
                   label=f"W{idx}L{idx} ({aux_angle:.1f}°)")
        
        # Mark center of flotation
        ax.plot(cf_new_y, cf_new_z, 'o', color=wl_colors[idx], markersize=8)
        ax.plot(-cf_new_y, cf_new_z, 'o', color=wl_colors[idx], markersize=8)
        
        # Update current center of flotation for next iteration
        # New CF is at distance yf from old CF along auxiliary waterline
        cf_along_aux_y = cf_current['y'] + yf * np.cos(aux_rad)
        cf_along_aux_z = cf_current['z'] + yf * np.sin(aux_rad)
        
        # Then find intersection with new waterline (perpendicular from this point)
        cf_current = {'y': cf_new_y, 'z': cf_new_z}
        wl_current_angle = aux_angle
        
        # Stop if we've reached 90 degrees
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
draw_waterlines(angles, body_plan_data, waterlines, labels, z_min, z_max, y_max, cf0_y, cf0_z, displacement)

print("\n=== Process Complete ===")
