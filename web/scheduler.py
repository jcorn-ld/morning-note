"""
In-process warm-up schedule: weekdays, every 5 minutes from 06:30 through 07:30 ET, so every cache is
warm for a 7am open. Enabled with MORNING_NOTE_SCHEDULER=1 (set in Railway's variables, unset locally).
"""

import logging

from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger

from multiplier.jobs.morning_run import run_morning


class CONFIG:
	TIMEZONE = 'America/New_York'
	DAYS = 'mon-fri'
	WINDOWS = (('6', '30-59/5'), ('7', '0-30/5'))   # (hour, minutes): 06:30, 06:35, ... 07:30
	MISFIRE_GRACE_SECONDS = 120

def build_scheduler() -> BackgroundScheduler:
	scheduler = BackgroundScheduler(timezone=CONFIG.TIMEZONE)
	for hour, minutes in CONFIG.WINDOWS:
		scheduler.add_job(
			run_morning,
			CronTrigger(day_of_week=CONFIG.DAYS, hour=hour, minute=minutes, timezone=CONFIG.TIMEZONE),
			id = f'morning_run_{hour}',
			max_instances = 1,
			coalesce = True,
			misfire_grace_time = CONFIG.MISFIRE_GRACE_SECONDS,
		)
	return scheduler

def start() -> BackgroundScheduler:
	scheduler = build_scheduler()
	scheduler.start()
	logging.info(f'morning run scheduled: {CONFIG.DAYS} {[f"{h}:{m}" for h, m in CONFIG.WINDOWS]} {CONFIG.TIMEZONE}')
	return scheduler
