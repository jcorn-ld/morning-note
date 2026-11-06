from web.scheduler import CONFIG, build_scheduler


def test_schedule_is_weekday_mornings_every_five_minutes():
	scheduler = build_scheduler()
	jobs = scheduler.get_jobs()
	assert len(jobs) == 2
	triggers = [str(job.trigger) for job in jobs]
	assert all("day_of_week='mon-fri'" in t for t in triggers)
	assert any("hour='6'" in t and "minute='30-59/5'" in t for t in triggers)
	assert any("hour='7'" in t and "minute='0-30/5'" in t for t in triggers)
	assert all(job.func.__name__ == "run_morning" for job in jobs)
	assert CONFIG.TIMEZONE == "America/New_York"
