
# maintenance/reports.py
# Import database functions from Django.
from django.db.models import Count, F

# Import database models.
# IMPORTANT: These model names must match your actual models.py.
from .models import Equipment, MaintenanceHistory, DieselFilling,DailyReading


# ---------------------------------------------------------
# 1. DIESEL REPORT
# ---------------------------------------------------------

def diesel_report(user_sites, date_from, date_to, site=None):

    # Get diesel filling records only for sites
    # that the logged-in user is allowed to access.
    #
    # Also filter records between the selected dates.
    qs = DieselFilling.objects.filter(
        equipment__site__in=user_sites,
        filled_date__range=(date_from, date_to),
    ).select_related("equipment", "equipment__site", "recorded_by")

    # If a particular site is selected,
    # show only diesel records for that site.
    if site:
        qs = qs.filter(equipment__site=site)

    # Display the latest diesel filling records first.
    return qs.order_by("-filled_date", "-id")


# ---------------------------------------------------------
# 2. EQUIPMENT REPORT
# ---------------------------------------------------------

def equipment_report(user_sites, site=None, eq_type=None):

    # Get equipment belonging to the user's permitted sites.
    qs = Equipment.objects.filter(
        site__in=user_sites
    ).select_related("site")

    # If a site is selected, filter by that site.
    if site:
        qs = qs.filter(site=site)

    # If an equipment type is selected,
    # filter by that type (DEG, AC, BAT, etc.).
    if eq_type:
        qs = qs.filter(equipment_type=eq_type)

    # Return the filtered equipment records.
    return qs.order_by("equipment_id")


# ---------------------------------------------------------
# 3. MAINTENANCE REPORT
# ---------------------------------------------------------
def maintenance_report(
    user_sites, date_from, date_to,
    site=None, status=None
):

    # Get maintenance records within selected date range
    qs = MaintenanceHistory.objects.filter(
        schedule__equipment__site__in=user_sites,
        completed_date__range=(date_from, date_to),
    ).select_related(
        "schedule__equipment__site",
        "technician"
    )

    # Filter by selected site
    if site:
        qs = qs.filter(
            schedule__equipment__site=site
        )

    # Filter by maintenance completion status
    if status == "on_time":
        qs = qs.filter(
            completed_date__lte=F("due_date")
        )

    elif status == "late":
        qs = qs.filter(
            completed_date__gt=F("due_date")
        )

    # Return newest records first
    return qs.order_by("-completed_date", "-id")

    



# ---------------------------------------------------------
# 4.DAILY READINGS REPORT
# ---------------------------------------------------------

def daily_readings_report(
    user_sites, date_from, date_to, site=None
):

    qs = DailyReading.objects.filter(
        equipment__site__in=user_sites,
        reading_date__range=(date_from, date_to),
    ).select_related(
        "equipment", "equipment__site", "recorded_by"
    )

    if site:
        qs = qs.filter(equipment__site=site)

    return qs.order_by("-reading_date", "-id")


# ---------------------------------------------------------
# 5. SITE SUMMARY
# ---------------------------------------------------------

def site_summary(user_sites):

    return user_sites.annotate(
        equipment_count=Count(
            "equipment", distinct=True
        )
    ).order_by("name")
