"""Independent volume oracle for a convex polygonal prism cut by an axis-aligned box."""

import argparse
import json
import math
import sys


def finite(value):
    x = float(value)
    if not math.isfinite(x) or abs(x) > 1e9:
        raise ValueError("coordinates and lengths must be finite and within +/-1e9")
    return x


def regular_polygon(sides, radius, rotation=0):
    radius, rotation = finite(radius), finite(rotation)
    if not isinstance(sides, int) or not 3 <= sides <= 1024 or radius <= 0:
        raise ValueError("use 3..1024 sides and a positive radius")
    phase = math.radians(rotation)
    return [(radius * math.cos(phase + math.tau * i / sides),
             radius * math.sin(phase + math.tau * i / sides)) for i in range(sides)]


def cross(a, b, p):
    return (b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0])


def area(points):
    if len(points) < 3:
        return 0.0
    anchor = points[0]
    return abs(math.fsum(cross(anchor, a, b)
                         for a, b in zip(points[1:], points[2:]))) / 2


def convex_loop(vertices):
    if isinstance(vertices, (str, bytes, dict)):
        raise ValueError("expected a sequence of coordinate pairs")
    pts = []
    for vertex in vertices:
        if not isinstance(vertex, (list, tuple)) or len(vertex) != 2:
            raise ValueError("each vertex must be a pair of numbers")
        if any(isinstance(n, bool) or not isinstance(n, (int, float)) for n in vertex):
            raise ValueError("each coordinate must be numeric")
        if len(pts) == 1024:
            raise ValueError("at most 1024 vertices are supported")
        x, y = vertex
        pts.append((finite(x), finite(y)))
    if len(pts) < 3 or len(set(pts)) != len(pts):
        raise ValueError("provide at least three distinct vertices without repeating the first")
    direction = 1 if cross(*pts[:3]) > 0 else -1
    for i, a in enumerate(pts):
        j = (i + 1) % len(pts)
        if any(direction * cross(a, pts[j], p) <= 0
               for k, p in enumerate(pts) if k not in (i, j)):
            raise ValueError("vertices must form one ordered strictly convex polygon")
    return pts


def clip_half_plane(points, axis, boundary, keep_above):
    result = []
    if not points:
        return result
    start = points[-1]
    for end in points:
        before = start[axis] - boundary
        after = end[axis] - boundary
        if (before < 0 < after) or (after < 0 < before):
            t = before / (before - after)
            other = 1 - axis
            value = start[other] + t * (end[other] - start[other])
            result.append((boundary, value) if axis == 0 else (value, boundary))
        inside = after >= 0 if keep_above else after <= 0
        if inside:
            result.append(end)
        start = end
    return result


def interval(low, high):
    low, high = finite(low), finite(high)
    if low > high:
        raise ValueError("each lower bound must be <= its upper bound")
    return low, high


def cut_volume(vertices, z_bounds, box):
    """Return original, removed and remaining volumes. Box order: xmin,xmax,ymin,ymax,zmin,zmax."""
    profile = convex_loop(vertices)
    z0, z1 = interval(*z_bounds)
    xmin, xmax, ymin, ymax, bottom, top = box
    cut_x = interval(xmin, xmax)
    cut_y = interval(ymin, ymax)
    cut_z = interval(bottom, top)
    overlap = profile
    for axis, (lo, hi) in enumerate((cut_x, cut_y)):
        overlap = clip_half_plane(overlap, axis, lo, True)
        overlap = clip_half_plane(overlap, axis, hi, False)
    height = max(0.0, min(z1, cut_z[1]) - max(z0, cut_z[0]))
    original = area(profile) * (z1 - z0)
    removed = area(overlap) * height
    return {"original": original, "removed": removed, "remaining": original - removed}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    shape = parser.add_mutually_exclusive_group(required=True)
    shape.add_argument("--regular", nargs=3, metavar=("SIDES", "RADIUS", "ROT_DEG"))
    shape.add_argument("--vertices", metavar="JSON", help="ordered [[x,y], ...] coordinate array")
    parser.add_argument("--z", required=True, type=float, nargs=2, metavar=("MIN", "MAX"))
    parser.add_argument("--box", required=True, type=float, nargs=6,
                        metavar=("XMIN", "XMAX", "YMIN", "YMAX", "ZMIN", "ZMAX"))
    parser.add_argument("--measured", type=float, help="remaining volume reported by the CAD engine")
    parser.add_argument("--tolerance", type=float, default=0.01, help="absolute volume tolerance (default 0.01)")
    args = parser.parse_args(argv)
    try:
        if args.regular is not None:
            sides, radius, degrees = args.regular
            points = regular_polygon(int(sides), radius, degrees)
        else:
            points = json.loads(args.vertices)
        result = cut_volume(points, args.z, args.box)
        if not math.isfinite(args.tolerance) or args.tolerance < 0:
            raise ValueError("tolerance must be finite and nonnegative")
        if args.measured is not None:
            if not math.isfinite(args.measured):
                raise ValueError("measured volume must be finite")
            result["error"] = args.measured - result["remaining"]
            result["within_tolerance"] = abs(result["error"]) <= args.tolerance
        print(json.dumps(result, allow_nan=False))
        return 0 if result.get("within_tolerance", True) else 1
    except (ValueError, TypeError, OverflowError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    sys.exit(main())
