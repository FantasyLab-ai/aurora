

def test_heave_stop_part_passes_its_checks():
    from f1car.joints.heave_stop import analyse
    r = analyse()
    assert all(r["checks"].values()), [k for k, ok in r["checks"].items() if not ok]
