from pulzus.incidents import decide


def test_success_keeps_up_and_resets_failures():
    d = decide(True, "up", 2, 3)
    assert d == d.__class__("up", 0, False, False)


def test_failures_below_threshold_do_not_open_incident():
    d = decide(False, "up", 1, 3)
    assert d.status == "up" and d.consecutive_failures == 2 and not d.open_incident


def test_threshold_opens_exactly_one_incident():
    d = decide(False, "up", 2, 3)
    assert d.status == "down" and d.open_incident
    again = decide(False, "down", 3, 3)
    assert again.status == "down" and not again.open_incident


def test_recovery_resolves_incident():
    d = decide(True, "down", 5, 3)
    assert d.status == "up" and d.resolve_incident and d.consecutive_failures == 0


def test_pending_monitor_first_failure_stays_pending():
    assert decide(False, "pending", 0, 3).status == "pending"
