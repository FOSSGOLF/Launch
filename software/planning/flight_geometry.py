"""First-order camera feasibility for a fixed range. No trajectory prediction.

Run python3 flight_geometry.py --help for units. Angles are degrees.
Camera positions are (+/-baseline/2, height, -setback) relative to the tee.
Both cameras tilt up and point inward. Frames are assumed to be rectified
for depth sensitivity, while field limits use the original viewing angles.
"""
import argparse
from math import atan, cos, degrees, radians, sin, tan


def overlap(z, baseline, yaw, pitch, half_width, half_height, height, focal):
    """Return centerline height interval and half-width at optical-axis height."""
    x = baseline / 2
    forward = z * cos(yaw) + x * sin(yaw)
    low = height + forward * tan(pitch - half_height)
    high = height + forward * tan(pitch + half_height)
    # Width at the plane y = height + forward*tan(pitch).
    # Both views must contain a point. Enforce |local_x| <= local_z*w/f.
    center = x*cos(yaw) - z*sin(yaw)
    limit = half_width / focal
    depth = forward / cos(pitch)
    slope = sin(yaw) * cos(pitch)
    width = min((limit*depth - center)/(cos(yaw) - limit*slope),
                (limit*depth + center)/(cos(yaw) + limit*slope))
    return low, high, max(0, width)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name, default, unit in [('lens',16,'mm'), ('baseline',8,'m'), ('setback',8,'m'),
                                ('height',1.5,'m'), ('yaw',3,'degrees inward per camera'),
                                ('pitch',7.2,'degrees above horizontal'), ('error',0.5,'pixels of total disparity error')]:
        p.add_argument('--'+name, type=float, default=default, help=f'{unit}, default {default}')
    a = p.parse_args()
    if min(a.baseline, a.setback, a.error) <= 0 or a.lens < 6 or not 0 <= a.yaw <= 30 or not 0 <= a.pitch <= 45:
        p.error('Use positive spacing, setback and error, lens >= 6 mm, yaw 0–30 and pitch 0–45 degrees.')
    f = a.lens / 0.00155  # IMX477 full resolution
    half_v = atan(1520/f)
    print(f'Ideal horizontal x vertical view: {2*degrees(atan(2028/f)):.1f} x {2*degrees(half_v):.1f} deg')
    print('yd from tee | ball px | depth sensitivity m | center heights m* | half width m')
    for yd in (5,10,20,50,100,150,200,250,300):
        z = yd*0.9144 + a.setback
        lo, hi, width = overlap(z, a.baseline, radians(a.yaw), radians(a.pitch), 2028, half_v, a.height, f)
        size = f * 0.04267 / z
        dz = z*z*a.error/(f*a.baseline)
        print(f'{yd:11d} | {size:7.2f} | {dz:19.2f} | {lo:6.1f} to {hi:5.1f}   | {width:6.1f}')
    print('* Vertical limits ignore horizontal clipping. Width is at central viewing height.')
    print('Zero width means no stereo overlap there. Geometry alone cannot establish detection.')


if __name__ == '__main__':
    main()
