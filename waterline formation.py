import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from scipy.interpolate import make_interp_spline


yf_value = 0
angles = [0, 5, 10, 15, 20, 30, 40, 50, 60, 70, 80, 90]

def yf_calculation(a_arr, b_arr, LEMMA = float(input("lemma = ?")), Delta = float(input("delta = ?"))):
    I = np.sum(a_arr + b_arr)
    II = np.sum(a_arr**2 - b_arr**2)
    III = np.sum(a_arr**3 + b_arr**3)
    Yf = II / (2 * I)
    IV = 2 * Yf
    DL = LEMMA / 12
    Ix = (III / 3) * LEMMA / 12
    Icorr = DL * I * (IV)**2
    Ix0 = Ix - Icorr
    BM = Ix0 / Delta

    print("Step I = (Σ(a+b)) = ", I)
    print("Step II (Σ(a^2-b^2)) = ", II)
    print("Step III(Σ(a^3+b^3)) = ", III)
    print("Step IV (2Yf) = ", IV)
    print("Step V (Ix) = ", Ix)
    print("Step VI (Icorr) = ", Icorr)
    print("Step VII(Ix0) = ", Ix0)
    print("Step VIII(BM) = ", BM)

    return Yf


def rotate_line(point, angle_deg, direction_vector):
    # Returns the new direction vector for line rotated by angle_deg from the direction_vector
    theta = np.radians(angle_deg)
    rotation_matrix = np.array([[np.cos(theta), -np.sin(theta)], [np.sin(theta), np.cos(theta)]])
    return np.dot(rotation_matrix, direction_vector)

def find_intersections(line_point, line_vec, boundaries):
    # Calculate where the line intersects boundaries (keel, deck, walls)
    # boundaries: [keel_y, deck_y, left_x, right_x]
    pass # Implementation needed: Geometry for intersection calculation

def draw_waterlines(angles, boundaries):
    global yf_value
    # Initialize origin points/line for W0L0 and its direction
    CF = np.array([0.0, 0.0])  # Initial centre of flotation, can be updated for actual coordinates.
    W0_dir = np.array([1.0, 0.0])  # Assume initial waterline is along x-axis
    waterlines = []
    
    for i, angle in enumerate(angles):
        
        # Step 1: Draw auxiliary waterline at 'angle' through CF
        aux_dir = rotate_line(CF, angle, W0_dir)
        # Extend the auxiliary line for visualization
        aux_line_points = [CF, CF + aux_dir * 10]
        
        # Step 2: Shift auxiliary waterline by yf/2 along previous waterline direction
        shifted_CF = CF + W0_dir * (yf_value/ 2)
        # Draw main waterline (operating) through shifted_CF with aux_dir
        main_line_points = [shifted_CF, shifted_CF + aux_dir * 10]
        
        # Step 3: Find intersection of perpendicular from yf point on auxiliary to main waterline
        # Actual geometry step would require additional vector and intersection math
        
        waterlines.append({
            'aux': aux_line_points,
            'main': main_line_points,
            'angle': angle,
            'CF': shifted_CF
        })
        
        # Update for next step: previous operating waterline and CF
        CF = shifted_CF
        W0_dir = aux_dir

        # --- 1. LOAD DATA ---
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

    # --- 2. Tchebychev coords and labels ---
    tchebychev_coords = np.array([
        -0.9331, -0.7113, -0.6333, -0.3667, -0.2887, -0.0669,
        0.0669,  0.2887,  0.3667,  0.6333,  0.7113,  0.9331
    ])
    labels = ['6A', '5A', '4A', '3A', '2A', '1A', '1F', '2F', '3F', '4F', '5F', '6F']
    waterlines = np.sort(data_df['z'].unique())
    n_waterlines = len(waterlines)

    # --- 3. CALCULATE STATION LINES ---
    station_xs_per_wl = {}
    for wl in waterlines:
        wl_data = data_df[data_df['z'] == wl]
        stations = np.sort(wl_data['x'].values)
        L = stations[-1] - stations[0]
        mid = (stations[-1] + stations[0]) / 2
        xs = mid + (L / 2) * tchebychev_coords
        station_xs_per_wl[wl] = xs

    # --- 4. HALF-BREADTH SPLINES FOR EACH STATION along waterline ---
    body_plan_data = {}
    for wli, wl in enumerate(waterlines):
        wl_data = data_df[data_df['z'] == wl]
        stations = np.sort(wl_data['x'].values)
        half_breadths = wl_data.set_index('x').loc[stations]['y'].values
        for si, label in enumerate(labels):
            station_x = station_xs_per_wl[wl][si]
            y_val = np.interp(station_x, stations, half_breadths)
            body_plan_data[(label, wli)] = y_val

    # --- 5. ASK USER WHICH WATERLINE TO ANALYZE (EASY MENU) ---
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
            print("Invalid input! Type a whole number (like 1, 2, ... {len(waterlines)}).")


    # --- 6. PLOT & CALCULATE INTERSECTIONS at SELECTED WATERLINE ---
    fig, ax = plt.subplots(figsize=(14, 10))

    from matplotlib.cm import get_cmap
    base_colors = get_cmap('tab10')
    mirror_pairs = [
        (0, 11), (1, 10), (2, 9), (3, 8), (4, 7), (5, 6)
    ]
    a_list = []
    b_list = []

    for pair_idx, (i1, i2) in enumerate(mirror_pairs):
        color = base_colors(pair_idx)
        for side, si in enumerate([i1, i2]):  # Only positive y (starboard) and negative y (port) once each
            label = labels[si]
            # Get half-breadth (y) vs waterline (z) for this station
            y_curve = np.array([body_plan_data[(label, wli)] for wli in range(n_waterlines)])
            z_curve = waterlines

            # Spline interpolation for smooth body line
            spline = make_interp_spline(z_curve, y_curve, k=3)
            z_dense = np.linspace(waterlines.min(), waterlines.max(), 400)
            y_dense = spline(z_dense)

            # Plot starboard
            ax.plot(y_dense, z_dense, color=color, linewidth=1.5)
            # Plot port side (mirrored)
            ax.plot(-y_dense, z_dense, color=color, linewidth=1.5)
            # Deck/keel lines
            ax.plot([y_dense[-1], -y_dense[-1]], [z_dense[-1], z_dense[-1]], color=color, linestyle='--', linewidth=1)
            ax.plot([y_dense[0], -y_dense[0]], [z_dense[0], z_dense[0]], color=color, linestyle='--', linewidth=1)
            # Labels
            if side == 0:  # only once per pair
                ax.text(y_dense[-1], z_dense[-1], f'{labels[i1]}', color=color, fontsize=12, ha='left', va='bottom')
                ax.text(-y_dense[-1], z_dense[-1], f'{labels[i2]}', color=color, fontsize=12, ha='right', va='bottom')

            # --- INTERSECTIONS ---
            # We'll analyze ONLY for user-chosen waterline and both port/starboard (mirrored) sides
            # For each station (label), analyze one body plan curve at a time

    
    for si, label in enumerate(labels):  # Loop through all 12 stations
        # Build spline curve (y vs z) for this station:
        y_curve = np.array([body_plan_data[(label, wli)] for wli in range(n_waterlines)])
        z_curve = waterlines

        spline = make_interp_spline(z_curve, y_curve, k=3)
        z_dense = np.linspace(waterlines.min(), waterlines.max(), 400)
        y_dense = spline(z_dense)

        a_this_station = []
        b_this_station = []
        intersections = []
        for mirrored in [1, -1]:  # starboard, port
            print(mirrored)
            y_curve_side = y_dense * mirrored
            diffs = z_dense - intersection_z
            sign_changes = np.where(np.diff(np.sign(diffs)))[0]
        
            for idx in sign_changes:
                t = (intersection_z - z_dense[idx]) / (z_dense[idx + 1] - z_dense[idx])
                inter_y = y_curve_side[idx] + t * (y_curve_side[idx + 1] - y_curve_side[idx])
                intersections.append(inter_y)
                #print('wtf  9',inter_y)
            
        
            intersections = sorted(intersections)
            #print('wwwwwwww',len(intersections))
            y0 = 0.0  # center of flotation
            #print('inatsbbbgssnsm:  ',intersections)

        if len(intersections) == 2:
            a_val = abs(intersections[1] - y0)
            b_val = abs(intersections[0] - y0)
        elif len(intersections) == 4:
            a_val = abs(intersections[3] - intersections[2])
            b_val = abs(intersections[1] - intersections[0])
        else:
            a_val = b_val = np.nan
        a_list.append(a_val)
        b_list.append(b_val)
        # At this point, a_this_station & b_this_station: [starboard, port] for current station
        # Append per-station results to overall list (each element gives a and b for one station)
    

    # Now, a_list and b_list hold [[starboard, port], ...] for each station.
    print("a values for each station (starboard, port):", a_list)
    print("b values for each station (starboard, port):", b_list)

    a_arr = np.array(a_list)  # shape (12, 2)
    b_arr = np.array(b_list)  # shape (12, 2)


    Yf = yf_calculation(a_arr, b_arr)

    # Once all curves plotted, add waterline visualization:
    for wl in waterlines:
        ax.plot([wl['aux'][0][0], wl['aux'][1][0]], 
                [wl['aux'][0][1], wl['aux'][1][1]], 
                color='red', linestyle='--', label=f'Aux at {wl["angle"]}°')
        ax.plot([wl['main'][0][0], wl['main'][1][0]], 
                [wl['main'][0][1], wl['main'][1][1]], 
                color='blue', label=f'Main at {wl["angle"]}°')
        ax.plot(*wl['CF'], 'ko')

    ax.set_xlabel('X')
    ax.set_ylabel('Y')
    ax.set_aspect('equal')
    plt.legend()
    plt.show()

    
 



boundaries = [0, 20, -20, 20] 

draw_waterlines(angles, boundaries)




