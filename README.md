# Profile Proof

Check the remaining volume of a vertical polygonal prism after an axis-aligned box cut. The Python library and CLI clip the original outline against the cutter's XY rectangle, compute the overlap area, and multiply by the shared Z interval. This gives an independent numerical reference for a CAD engine's subtraction result.

## Run the checker

Python 3.8 or later, standard library only. These commands use the dimensions from Sculta issue #917 in millimetres.

```sh
python profileproof.py --regular 8 50 22.5 --z 0 10 --box 45.194 47.194 -5 5 -10 20
python profileproof.py --regular 8 50 22.5 --z 0 10 --box 45.194 47.194 -5 5 -10 20 --measured 76336.68647301797
python profileproof.py --vertices '[[0,0],[2,0],[2,2],[0,2]]' --z 0 4 --box 1 3 0.5 1.5 1 3 --measured 14
python -B -m unittest -v
```

The first command returns 70,710.678119 mm³ before the cut, 99.997663 mm³ removed and 70,610.680456 mm³ remaining. The measured upstream result in the second command is too large by 5,726.006017 mm³. The third tests a cutter with partial overlap along Z. Exit codes are 0 for a valid computation or matching measurement, 1 for a volume mismatch and 2 for invalid input. Use `--tolerance` to set the absolute tolerance in cubic input units (default 0.01).

Use `--regular SIDES CIRCUMRADIUS ROTATION_DEGREES` for a polygon centred at the origin, or `--vertices` for a translated or irregular outline. Supply one strictly convex loop of 3–1024 vertices in either winding order, without a duplicate endpoint. Coordinates are finite and bounded to ±10⁹. The API is `cut_volume(vertices, (zmin,zmax), (xmin,xmax,ymin,ymax,zmin,zmax))`. Inputs describe straight edges. Holes, concave loops, curved profiles, tilted prisms and rotated cutters are outside the checker’s domain. The computation uses double precision; use an appropriate tolerance for your units and coordinate scale.

## Reproduced upstream defect

[Sculta issue #917](https://github.com/wrong-nebula/sculta/issues/917) was reported by milnet01. Contributors in the issue discuss a circle-fit threshold, demonstrate failures with 16-sided profiles, and document earlier fork fixes. At the [pinned upstream revision](https://github.com/wrong-nebula/sculta/commit/36d0cfe89252ebdfd3bd8918f3783af2e897d275) (v0.6.0), the [profile constructors](https://github.com/wrong-nebula/sculta/blob/36d0cfe89252ebdfd3bd8918f3783af2e897d275/crates/sculta-lang/src/pipeline.rs#L6620-L6663) return lists of coordinates. The [extrusion surface classifier](https://github.com/wrong-nebula/sculta/blob/36d0cfe89252ebdfd3bd8918f3783af2e897d275/crates/sculta-core/src/curves.rs#L718-L753) labels a closed co-circular loop of eight or more vertices as a cylinder. A later subtractive cut can refine polygon walls out toward that cylinder.

The following measurements came from native `sculta_lang::eval_script` on the pinned source, using `Scene::get_part`, `signed_volume` and mesh bounding boxes.

| Profile and slot | Original volume | Remaining on upstream | Remaining with patch | Original / upstream / patched X extent |
| --- | ---: | ---: | ---: | --- |
| 8 sides, 2 × 10 cutter | 70,710.678119 | 76,336.686473 | 70,610.680456 | 92.387953 / 100 / 92.387953 |
| 16 sides, 0.4 × 10 cutter | 76,536.686473 | 77,996.128806 | 76,516.686471 | 98.078528 / 100 / 98.078528 |

Both prisms have circumradius 50 mm and height 10 mm. They are rotated by half a side interval. The cutters are 30 mm tall and centred at the coordinates given in the issue and its follow-up. The octagon cutter's rounded centre explains the small difference from exactly 100 mm³.

## Patch and regression tests

The [patch](patches/sculta-917.patch) records a faceted flag on each regular polygon's own list value. Four-corner rectangles carry it as well. A planar Boolean operation preserves the flag when both operands have it. During extrusion, cylindrical faces inferred on such a profile receive planar geometry from their actual vertices and normals. A sampled circle of the same radius and vertex count keeps its own surface classification, including in the same script. The operation cache key distinguishes the two profile values.

The patch covers both piped and function-call extrusion of these tagged profiles. An explicit `holes=` argument bypasses the retagging pass, even when an outer profile is faceted. Mixed line/arc profiles, hand-written point lists and arbitrary list or sketch transformations do not in general retain a faceted guarantee. Native callers that pass raw coordinates directly to `sculta-core` retain the upstream heuristic. General edge-by-edge provenance, STEP export validation and the full upstream integration suite are outside the verified scope.

In a clean checkout of `36d0cfe89252ebdfd3bd8918f3783af2e897d275`, copy [profile_proof_917.rs](upstream-tests/profile_proof_917.rs) into `crates/sculta-lang/tests/`. Then run:

```sh
cargo test --locked -p sculta-lang --test profile_proof_917
git apply --check /path/to/profile-proof/patches/sculta-917.patch
git apply /path/to/profile-proof/patches/sculta-917.patch
cargo test --locked -p sculta-lang --test profile_proof_917
cargo test --locked -p sculta-lang --lib
```

The first command failed all four tests on the unmodified source. After applying the patch, all four passed: octagon volume and extent, 16/32-sided shallow slots, a far-side rectangular notch, and same-vertex circle/polygon discrimination in both evaluation orders. All 12 existing language-library unit tests passed. Native verification used Rust 1.95.0 for Windows GNU, with a temporary workspace containing the pinned core and language crates plus a measurement harness. The upstream dependency versions were preserved. To remove just the patch in a matching checkout, use `git apply -R /path/to/profile-proof/patches/sculta-917.patch`.

## License

MIT. The upstream patch context is copyright 2026 wrong-nebula and Sculta contributors. See [LICENSE](LICENSE) and [Sculta’s original license](https://github.com/wrong-nebula/sculta/blob/36d0cfe89252ebdfd3bd8918f3783af2e897d275/LICENSE).
