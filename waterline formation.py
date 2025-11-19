import numpy as np
import matplotlib.pyplot as plt

def rotate_line(point, angle_deg, direction_vector):
    # Returns the new direction vector for line rotated by angle_deg from the direction_vector
    theta = np.radians(angle_deg)
    rotation_matrix = np.array([[np.cos(theta), -np.sin(theta)], [np.sin(theta), np.cos(theta)]])
    return np.dot(rotation_matrix, direction_vector)

def find_intersections(line_point, line_vec, boundaries):
    # Calculate where the line intersects boundaries (keel, deck, walls)
    # boundaries: [keel_y, deck_y, left_x, right_x]
    pass # Implementation needed: Geometry for intersection calculation

def draw_waterlines(angles, yf, boundaries):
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
        shifted_CF = CF + W0_dir * (yf / 2)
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
    
    # Visualization
    fig, ax = plt.subplots()
    for wl in waterlines:
        ax.plot([wl['aux'][0][0], wl['aux'][1][0]], [wl['aux'][0][1], wl['aux'][1][1]], color='red', linestyle='--', label=f'Aux at {wl["angle"]}°')
        ax.plot([wl['main'][0][0], wl['main'][1][0]], [wl['main'][0][1], wl['main'][1][1]], color='blue', label=f'Main at {wl["angle"]}°')
        ax.plot(*wl['CF'], 'ko')
    ax.set_xlabel('X')
    ax.set_ylabel('Y')
    ax.set_aspect('equal')
    plt.legend()
    plt.show()

# Example parameters
angles = [0, 5, 10, 15, 20, 30, 40, 50, 60, 70, 80, 90]
yf = 2  # Example shift value
boundaries = [0, 10, -5, 5]  # Example: keel at y=0, deck at y=10, left wall at x=-5, right wall at x=5

draw_waterlines(angles, yf, boundaries)
