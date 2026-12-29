
# maintenance/reports.py
# Import database functions from Django.
from django.db.models import Sum, Count

# Import database models.
# IMPORTANT: These model names must match your actual models.py.
from .models import Site, Equipment, MaintenanceSchedule, MaintenanceHistory, MaintenanceAttachment, DieselFilling,DailyReading

# Import the DieselFill model.
# IMPORTANT: Confirm this model exists in your fuel.py.
from .fuel import DieselFill


# ---------------------------------------------------------
# 1. DIESEL REPORT
# ---------------------------------------------------------

def diesel_report(user_sites, date_from, date_to, site=None):

    # Get diesel filling records only for sites
    # that the logged-in user is allowed to access.
    #
    # Also filter records between the selected dates.
    qs = DieselFill.objects.filter(
        equipment__site__in=user_sites,
        date__range=(date_from, date_to),
    ).select_related("equipment", "equipment__site")

    # If a particular site is selected,
    # show only diesel records for that site.
    if site:
        qs = qs.filter(equipment__site=site)

    # Display the latest diesel filling records first.
    return qs.order_by("-date")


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
    return qs


# ---------------------------------------------------------
# 3. MAINTENANCE REPORT
# ---------------------------------------------------------

def maintenance_report(
    user_sites, date_from, date_to, site=None, status=None
):

    # Get maintenance records belonging to permitted sites
    # within the selected date range.
    qs = MaintenanceRecord.objects.filter(
        equipment__site__in=user_sites,
        date__range=(date_from, date_to),
    ).select_related("equipment", "equipment__site")

    # Filter by selected site, if provided.
    if site:
        qs = qs.filter(equipment__site=site)

    # Filter by maintenance status, if provided.
    if status:
        qs = qs.filter(status=status)

    # Return the filtered maintenance records.
    return qs


# ---------------------------------------------------------
# 4. SITE SUMMARY
# ---------------------------------------------------------

def site_summary(user_sites):

    # Get the permitted sites and calculate
    # the number of equipment records at each site.
    #
    # distinct=True prevents duplicate equipment counts
    # if joins create duplicate rows.
    return user_sites.annotate(
        equipment_count=Count("equipment", distinct=True),
    )
