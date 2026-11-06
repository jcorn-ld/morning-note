import os
import sys

from django.apps import AppConfig


class WebConfig(AppConfig):
	name = "web"

	def ready(self):
		if os.environ.get("MORNING_NOTE_SCHEDULER", "0") != "1":
			return
		if "runserver" in sys.argv and os.environ.get("RUN_MAIN") != "true":
			return   # the dev server's autoreloader parent; only the child serves requests
		from web import scheduler
		scheduler.start()
