"""Perspective floor and running path, relative to the buddy's resting feet."""

from bisect import bisect_right
from dataclasses import dataclass
from itertools import accumulate, pairwise
from math import atan2, degrees, floor, hypot


@dataclass(frozen=True)
class RunPose:
    x: float
    y: float
    scale: float
    view: int
    frame: int
    bank_degrees: float  # Positive tilts the torso towards screen-right.


def project_ground(x: float, z: float) -> tuple[float, float, float]:
    """Project a point on the floor; +x goes right and +z goes into the screen.

    One world unit spans one screen pixel at the reminder's resting position.
    The third result is the local perspective scale for the runner or a prop.
    """
    scale = _CAMERA_DISTANCE / (_CAMERA_DISTANCE + z)
    return x * scale, -232.0 * (1.0 - scale), scale


_CAMERA_DISTANCE = 240.0
# The two cubic Bézier curves share a tangent at the far-left bank.
_CONTROL_POINTS = (
    (550, 400), (520, 595), (-380, 595), (-330, 320),
    (-280, 45), (30, 120), (0, 0),
)


def _curve(parameter: float) -> tuple[float, float]:
    start = 0 if parameter < 1 else 3
    t = parameter - start // 3
    u = 1.0 - t
    weights = (u**3, 3*u*u*t, 3*u*t*t, t**3)
    points = _CONTROL_POINTS[start:start+4]
    return (sum(w*x for w, (x, _) in zip(weights, points)),
            sum(w*z for w, (_, z) in zip(weights, points)))


# Sample arc length once. This keeps the cadence steady through both bends
# and lets a late timer tick advance to the correct pose without a catch-up loop.
_SAMPLES_PER_CURVE = 64
_GROUND = tuple(_curve(i / _SAMPLES_PER_CURVE) for i in range(2 * _SAMPLES_PER_CURVE + 1))
_DISTANCES = tuple(accumulate((hypot(x2-x1, z2-z1) for (x1, z1), (x2, z2) in pairwise(_GROUND)), initial=0.0))
_LENGTH = _DISTANCES[-1]
_STRIDES = round(_LENGTH / 220.0)


def _segment(distance: float) -> int:
    return max(0, min(len(_GROUND) - 2, bisect_right(_DISTANCES, distance) - 1))


def _tangent(index: int) -> tuple[float, float]:
    x, z = _GROUND[index]
    next_x, next_z = _GROUND[index+1]
    length = _DISTANCES[index+1] - _DISTANCES[index]
    return (next_x-x) / length, (next_z-z) / length


def sample_run(progress: float, departing: bool = False) -> RunPose:
    """Sample an approach or departure at normalized elapsed time in [0, 1]."""
    t = max(0.0, min(1.0, progress))
    if departing:
        t = 1.0 - t
    # Enter at pace and brake during the final strides. The exit accelerates
    # from the same resting spot and runs back into the distance.
    fraction = (6*t - t**6) / 5
    distance = fraction * _LENGTH
    index = _segment(distance)
    x, z = _GROUND[index]
    dx, dz = _tangent(index)
    along_segment = distance - _DISTANCES[index]
    x += along_segment * dx
    z += along_segment * dz
    screen_x, screen_y, scale = project_ground(x, z)

    heading = atan2(-dx, -dz)
    if departing:
        heading = atan2(dx, dz)
    camera_bearing = atan2(x, z + _CAMERA_DISTANCE)
    view = floor(degrees(heading - camera_bearing) / 45 + 0.5) % 8

    # Lean towards the center of the bend. Compare floor tangents on either
    # side of the current spot, then fade the lean as the runner slows.
    prior_dx, _ = _tangent(_segment(distance - 25))
    next_dx, _ = _tangent(_segment(distance + 25))
    bank = max(-12.0, min(12.0, 38.0 * (next_dx - prior_dx))) * (1-t**5)**2
    travelled = 1.0 - fraction if departing else fraction
    frame = floor(travelled * _STRIDES * 8) % 8
    return RunPose(screen_x, screen_y, scale, view, frame, bank)
