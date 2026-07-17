import numpy as np
import math

def find_line_intersections(lines, min_angle):
    intersections = []

    if lines is None:
        return intersections

    min_angle_rad = np.deg2rad(min_angle)

    for i in range(len(lines)):
        for j in range(i + 1, len(lines)):
            line1 = lines[i][0]
            line2 = lines[j][0]

            x1, y1, x2, y2 = line1
            x3, y3, x4, y4 = line2

            dx1, dy1 = x2 - x1, y2 - y1
            dx2, dy2 = x4 - x3, y4 - y3

            angle = np.arccos((dx1 * dx2 + dy1 * dy2) / (np.sqrt(dx1**2 + dy1**2) * np.sqrt(dx2**2 + dy2**2)))

            if min_angle_rad <= angle <= np.pi - min_angle_rad:
                denom = dx1 * dy2 - dy1 * dx2
                if denom != 0:
                    t1 = ((x1 - x3) * dy2 + (y3 - y1) * dx2) / denom
                    intersection_x = int(x1 + t1 * dx1)
                    intersection_y = int(y1 + t1 * dy1)
                    intersections.append((intersection_x, intersection_y))

    return intersections
