from django.urls import path

from web import views

urlpatterns = [
	path("", views.index, name="index"),
	path("panel/<str:ticker>/", views.position_panel, name="position_panel"),
	path("api/ohlc/<str:ticker>/", views.ohlc_json, name="ohlc_json"),
]
