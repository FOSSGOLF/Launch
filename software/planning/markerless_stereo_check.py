"""Local sensitivity check for a rear stereo launch monitor. Python 3, no packages.

Run 'python3 markerless_stereo_check.py' or pass --help.
This is a proposed geometry experiment, not measured camera performance.
Distances in mm. Coordinates use x right, y down, z downrange.
"""
import argparse
from math import atan, atan2, cos, degrees, radians, sin, sqrt


def project(point, camera_x, aim_z, f_px):
    """Toe in to (0, 0, aim_z). Ignore lens distortion and principal point."""
    x, y, z = point
    yaw = atan2(-camera_x, aim_z)
    c, s = cos(yaw), sin(yaw)
    xp = c * (x - camera_x) - s * z
    zp = s * (x - camera_x) + c * z
    if zp <= 0:
        raise ValueError("Point behind camera")
    return f_px * xp / zp, f_px * y / zp


def rotate(p, axis, theta):
    q = list(p)
    i, j = (axis + 1) % 3, (axis + 2) % 3
    q[i] = cos(theta) * p[i] - sin(theta) * p[j]
    q[j] = sin(theta) * p[i] + cos(theta) * p[j]
    return q


def flatten(points, b, z, f):
    return [coord for cam in (-b / 2, b / 2) for x, y, dz in points
            for coord in project((x, y, z + dz), cam, z, f)]


def yaw_sigma(b, z, f, depth, noise):
    """Marginalize over 3 translations and 2 other rotations by orthogonal projection.

    Six fully visible, known material points, equal independent Gaussian pixel noise.
    The two inner features protrude toward the camera. They are not silhouette extrema.
    """
    pts = [(x, y, 0) for x in (-40, 40) for y in (-17, 17)]
    pts += [(-18, -5, -depth), (18, 4, -0.6 * depth)]
    basis = []
    # Process yaw last to isolate the part of yaw motion that other parameters cannot fit.
    for dof in (0, 1, 2, 3, 5, 4):
        h = 1e-3 if dof < 3 else 1e-6
        def observe(step):
            if dof < 3:
                moved = [[v + (step if i == dof else 0) for i, v in enumerate(p)]
                         for p in pts]
            else:
                moved = [rotate(p, dof - 3, step) for p in pts]
            return flatten(moved, b, z, f)
        col = [(a - d) / (2 * h) for a, d in zip(observe(h), observe(-h))]
        for unit in basis:
            dot = sum(v * u for v, u in zip(col, unit))
            col = [v - dot * u for v, u in zip(col, unit)]
        norm = sqrt(sum(v * v for v in col))
        if norm < 1e-10:
            return float('inf')
        basis.append([v / norm for v in col])
    return degrees(noise / norm)


def common_width(b, z, f, plane_z):
    """Width shared by the two symmetric 1280-pixel cameras at center height."""
    h = atan(640 / f)
    a = atan2(b / 2, z)
    low = -b / 2 + plane_z * sin(a - h) / cos(a - h)
    high = -b / 2 + plane_z * sin(a + h) / cos(a + h)
    return 2 * max(0, min(high, -low))


def row(b, z, lens, noise):
    f = lens / 0.003
    # Ideal rectified disparity change when an 80 mm segment rotates 1 degree.
    dz = 40 * sin(radians(1))
    delta = f * b * (1 / (z - dz) - 1 / (z + dz))
    return (z, b, lens, degrees(2 * atan2(b / 2, z)), f * 42.67 / z,
            f * 80 / z, delta, common_width(b, z, f, z - 600),
            *(yaw_sigma(b, z, f, d, noise) for d in (0, 10, 30)))


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--noise', type=float, default=0.25, help='image noise SD per coordinate, px')
    ap.add_argument('--speed', type=float, default=50, help='club speed, m/s')
    ap.add_argument('--radius', type=float, default=2, help='illustrative horizontal turn radius, m')
    a = ap.parse_args()
    if min(a.noise, a.speed, a.radius) <= 0:
        ap.error('arguments must be positive')
    print('Zmm Bmm fmm view_deg ball_px span_px change_px overlap_mm yaw_SD_deg_at_depth_0_10_30mm')
    for z, b, lens in [(2440, 300, 8), (2000, 150, 8), (2000, 300, 8),
                       (2000, 300, 12), (2000, 450, 8), (1600, 300, 8)]:
        print('%d %d %d %.2f %.1f %.1f %.3f %.0f %.2f %.2f %.2f' % row(b, z, lens, a.noise))
    print('fps frame_ms step_mm chance_last_within_1ms median_chord_bias_deg')
    for fps in (120, 144, 253, 453, 500, 1000):
        # Uniform shot phase. For a locally circular horizontal path the chord
        # direction equals the tangent halfway between the last two samples.
        print('%d %.3f %.1f %.1f%% %.2f' % (fps, 1000/fps, 1000*a.speed/fps,
              100 * min(fps / 1000, 1), degrees(a.speed / (fps * a.radius))))


if __name__ == '__main__':
    main()
