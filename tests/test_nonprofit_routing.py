from nonprofit_routing import NonprofitJob, NonprofitRoutingService


def test_all_nonprofit_jobs_share_the_selected_capability_and_exclusion():
    service = NonprofitRoutingService()
    jobs = [
        NonprofitJob("donor receipt", "donor@example.org", "Receipt"),
        NonprofitJob("volunteer reminder", "volunteer@example.org", "Reminder"),
        NonprofitJob("campaign report", "board@example.org", "Report"),
    ]

    decisions = [service.decide(job, "incumbent-email") for job in jobs]

    assert [decision.capability for decision in decisions] == ["ai.chat", "ai.chat", "ai.chat"]
    assert {decision.excluded_provider for decision in decisions} == {"incumbent-email"}
