import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from scipy.interpolate import make_interp_spline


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

a_list = []
b_list = []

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


def yf_calculation(a_arr, b_arr):
    # ---- I: Σ(a + b) ----
    I = np.sum(a_arr + b_arr)

    # ---- II: Σ(a^2 - b^2) ----
    II = np.sum(a_arr**2 - b_arr**2)

    # ---- III: Σ(a^3 + b^3) ----
    III = np.sum(a_arr**3 + b_arr**3)

    # ---- IV: 2*Yf = II/I, so Yf = II/(2*I) ----
    Yf = II / (2 * I)
    IV = 2* Yf

    # ---- V: Ix = (III/3)*lwl ----
    selected_wl = waterlines[selection - 1]
    # Filter DataFrame for points at this waterline
    wl_data = data_df[data_df['z'] == selected_wl]
    x_positions = wl_data['x']
    lwl_length = x_positions.max() - x_positions.min()
    Ix = (III / 3) * lwl_length / 12
    
    # ---- VI: Icorr = DI = (DL)*(I)*(IV)**2 ----
    # DL = distance between stations; for uniform spacing:
    DL = lwl_length / 12
    Icorr = DL * I * (IV)**2  # type: ignore # but IV = II/I above, so IV is just II/I
    
    # ---- VII: Ix0 = Ix - Icorr ----
    Ix0 = Ix - Icorr
    
    # ---- VIII: BM = Ix0 / Delta ----
    # Get breadth (maximum |y| for selected waterline)
    wl_data = data_df[data_df['z'] == selected_wl]
    breadth = 2*wl_data['y'].abs().max()
    # Get block coefficient from user
    while True:
        try:
            block_coefficient = float(input("Enter the block coefficient of the vessel: "))
            break
        except ValueError:
            print("Invalid input. Please enter a numeric value.")
    # Calculate displacement
    displacement = lwl_length * selected_wl * breadth * block_coefficient
    print(f"\nVessel Displacement at waterline z={selected_wl:.3f}: {displacement:.3f} cubic meters")
    
    BM = Ix0 / displacement

    print("Step I  (Σ(a+b))    = ", I)
    print("Step II (Σ(a^2-b^2)) = ", II)
    print("Step III(Σ(a^3+b^3)) = ", III)
    print("Step IV (2Yf)         = ", IV)
    print("Step V  (Ix)         = ", Ix)
    print("Step VI (Icorr)      = ", Icorr)
    print("Step VII(Ix0)        = ", Ix0)
    print("Step VIII(BM)        = ", BM)

    return Yf

ax.set_xlabel('Half-breadth (y)')
ax.set_ylabel('Waterline (z)')
ax.set_title('Tchebychev Body Plan with Cubic Splines (choose waterline interactively)')
ax.axhline(intersection_z, color='gray', lw=1, ls=':')  # shows analyzed waterline
ax.grid(True)
ax.set_aspect('equal', 'box')

print("\na values (distances from CoF):", a_list)
print("b values (distances from CoF):", b_list)
plt.show()


def calculate_a_b(body_plan_data, labels, waterlines, intersection_z):
    a_list = []
    b_list = []
    n_waterlines = len(waterlines)
    
    for si, label in enumerate(labels):  # Loop through all stations
        y_curve = np.array([body_plan_data[(label, wli)] for wli in range(n_waterlines)])
        z_curve = waterlines

        spline = make_interp_spline(z_curve, y_curve, k=3)
        z_dense = np.linspace(waterlines.min(), waterlines.max(), 400)
        y_dense = spline(z_dense)

        intersections = []
        for mirrored in [1, -1]:  # Starboard & port
            y_curve_side = y_dense * mirrored
            diffs = z_dense - intersection_z
            sign_changes = np.where(np.diff(np.sign(diffs)))[0]
            
            for idx in sign_changes:
                t = (intersection_z - z_dense[idx]) / (z_dense[idx + 1] - z_dense[idx])
                inter_y = y_curve_side[idx] + t * (y_curve_side[idx + 1] - y_curve_side[idx])
                intersections.append(inter_y)

        intersections = sorted(intersections)
        y0 = 0.0  # Centre of flotation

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
        
    return np.array(a_list), np.array(b_list)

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



a_arr, b_arr = calculate_a_b(body_plan_data, labels, waterlines, intersection_z)
Yf = yf_calculation(a_arr, b_arr)

