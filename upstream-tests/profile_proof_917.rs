use sculta_core::analytic::AnalyticSurface;
use sculta_core::scene::Scene;
use sculta_lang::{eval_script, Dialect};

fn assert_slot(profile: &str, width: f64, span: f64, center: f64, expected: f64) {
    let script = format!("units(\"mm\")\nprofile = {profile}\noriginal = profile | extrude2d(0, 10)\nslotted = profile | extrude2d(0, 10) | cut(box({width}, {span}, 30, at=({center}, 0, 5)))");
    let mut scene = Scene::new();
    eval_script(&mut scene, Dialect::Pipe, &script).unwrap();
    let original = scene.get_part("original").unwrap();
    let slotted = scene.get_part("slotted").unwrap();
    let removed = original.signed_volume() - slotted.signed_volume();
    assert!((removed - expected).abs() < 0.01, "removed {removed}, expected {expected}");
    assert!((original.aabb().size().x - slotted.aabb().size().x).abs() < 1e-6);
}

#[test]
fn octagon() {
    assert_slot("regpoly2d(8, 50, rot=22.5)", 2.0, 10.0, 46.194, 99.997663);
}

#[test]
fn shallow_16_and_32() {
    for n in [16, 32] {
        let profile = format!("regpoly2d({n}, 50, rot={})", 180.0 / f64::from(n));
        let center = 50.0 * (std::f64::consts::PI / f64::from(n)).cos();
        assert_slot(&profile, 0.4, 2.0, center, 4.0);
    }
}

#[test]
fn opposite_notch() {
    assert_slot("regpoly2d(16, 50, rot=11.25) | cut2d(rect2d(20, 20, at=(-50, 0)))",
                0.4, 2.0, 49.039264, 4.0);
}

#[test]
fn same_vertices_have_distinct_walls_in_the_same_scene() {
    for order in [true, false] {
        let poly = "facets = regpoly2d(16, 50)\npolygon = extrude2d(facets, 0, 10)";
        let circle = "ring = circle2d(50, segs=16)\nround = extrude2d(ring, 0, 10)";
        let (first, second) = if order { (poly, circle) } else { (circle, poly) };
        let mut scene = Scene::new();
        eval_script(&mut scene, Dialect::Pipe, &format!("{first}\n{second}")).unwrap();
        for (name, expect_round) in [("polygon", false), ("round", true)] {
            let mesh = scene.get_part(name).unwrap();
            let round = mesh.faces.iter().filter_map(|f| f.surface).any(|s|
                matches!(mesh.surfaces[s.id as usize], AnalyticSurface::Cylinder { .. }));
            assert_eq!(round, expect_round, "{name}");
        }
    }
}
