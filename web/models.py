from django.db import models


class Brief(models.Model):
	"""
	One row per position per morning, written by `manage.py refresh_brief`.
	The web service and the cron service share this table and nothing else,
	since Railway containers do not share a filesystem.
	"""

	as_of = models.DateField(db_index=True)
	ticker = models.CharField(max_length=16)
	side = models.CharField(max_length=8, blank=True)
	summary = models.TextField(blank=True)
	payload = models.JSONField(default=dict, blank=True)
	created_at = models.DateTimeField(auto_now_add=True)

	class Meta:
		unique_together = [("as_of", "ticker")]
		ordering = ["ticker"]

	def __str__(self):
		return f"{self.as_of} {self.ticker}"
