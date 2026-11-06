import datetime

import pytz
from dateutil.relativedelta import relativedelta


class NYSETime(datetime.datetime):
	TIME_ZONE = pytz.timezone("America/New_York")
	FRIDAY = 4
	SATURDAY = 5
	SUNDAY = 6

	def __new__(cls, year=None, month=None, day=None, hour=0, minute=0, second=0, microsecond=0, tzinfo=None):
		if isinstance(year, (bytes, bytearray)):
			# Called by pickle
			self = super().__new__(cls, year)
		else:
			self = super().__new__(cls, year=year, month=month, day=day, hour=hour, minute=minute, second=0, microsecond=0, tzinfo=None)
		self.replace(tzinfo=cls.TIME_ZONE)
		return self

	@staticmethod
	def from_timestamp(milliseconds=None):
		time = milliseconds / 1000
		date_time = datetime.datetime.fromtimestamp(time).astimezone(NYSETime.TIME_ZONE)
		nyse_time = NYSETime(date_time.year, date_time.month, date_time.day, date_time.hour, date_time.minute,
							 date_time.second)
		datetime.datetime.fromtimestamp(milliseconds / 1000).astimezone(zoneinfo.ZoneInfo("America/New_York"))
		return nyse_time

	def plus_delta(self, years=0, months=0, weeks=0, days=0, hours=0, minutes=0, seconds=0):
		new_date = self + relativedelta(years=years, weeks=weeks, months=months, days=days, hours=hours, minutes=minutes, seconds=seconds)
		return new_date