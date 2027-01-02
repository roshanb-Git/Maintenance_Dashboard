from django.urls import path
from . import views



urlpatterns = [
    path("", views.dashboard, name="dashboard"),
    path("todo/", views.todo, name="todo"),
    path("equipment/", views.equipment_list, name="equipment"),
    path("diesel/",views.diesel , name="diesel" ),
    path("diesel/readings/", views.daily_readings, name="daily_readings"),
    path("reports/", views.reports, name="reports"),
    path("maintenance/<int:schedule_id>/complete/", views.complete_maintenance,
         name="complete_maintenance"),
    #path("equipment/<int:equipment_id>/", views.equipment_detail, name="equipment_detail"),
    path("equipment/<int:equipment_id>/diesel/add/", views.add_diesel, name="add_diesel"),
    path("history/", views.history, name="history"),
    path("reports/diesel/", views.diesel_reports, name="diesel_reports"),
    path("reports/equipment/", views.equipment_reports, name="equipment_reports"),
    path("reports/daily-readings/",views.daily_readings_reports,name="daily_readings_reports"),
]



