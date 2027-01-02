
from django import forms
from django.utils import timezone

from .models import Site, Equipment, MaintenanceHistory, DieselFilling, DailyReading


YES_NO = [(True, "Yes"), (False, "No")]

def to_bool(value):
    return value in (True, "True", "true", "1")

class DailyReadingForm(forms.ModelForm):
    water_level_checked = forms.TypedChoiceField(
        label="Water level checked", choices=YES_NO, coerce=to_bool, initial=False,
        widget=forms.Select(attrs={"class": "form-select form-select-sm"}),
    )
    oil_level_checked = forms.TypedChoiceField(
        label="Oil level checked", choices=YES_NO, coerce=to_bool, initial=False,
        widget=forms.Select(attrs={"class": "form-select form-select-sm"}),
    )

    class Meta:
        model = DailyReading
        fields = ["reading_date", "equipment", "running_hours",
                  "water_level_checked", "oil_level_checked",
                  "battery_voltage", "remarks"]
        widgets = {
            "reading_date": forms.DateInput(attrs={"type": "date", "class": "form-control form-control-sm"}),
            "equipment": forms.Select(attrs={"class": "form-select form-select-sm"}),
            "running_hours": forms.NumberInput(attrs={"class": "form-control form-control-sm", "step": "0.1"}),
            "battery_voltage": forms.NumberInput(attrs={"class": "form-control form-control-sm", "step": "0.1"}),
            "remarks": forms.TextInput(attrs={"class": "form-control form-control-sm"}),
        }

    def __init__(self, *args, sites=None, **kwargs):
        super().__init__(*args, **kwargs)
        qs = Equipment.objects.filter(equipment_type="DEG", active=True)
        if sites is not None:
            qs = qs.filter(site__in=sites)
        self.fields["equipment"].queryset = qs



class MaintenanceUpdateForm(forms.ModelForm):

    attachment = forms.FileField(
        required=False, 
        help_text="Upload a maintenance photo or report")

    class Meta:
        model = MaintenanceHistory
        fields = ["completed_date","remarks",]

        widgets = {
            "completed_date": forms.DateInput(
                attrs={"type": "date"},
                format="%Y-%m-%d"
            ),
            "remarks": forms.Textarea(attrs={"rows": 4}),
        }

    def clean_completed_date(self):

        completed_date = self.cleaned_data["completed_date"]
        if completed_date > timezone.localdate():
            raise forms.ValidationError(
                "Completion date cannot be in the future."
            )

        return completed_date
    



class DieselFillingForm(forms.ModelForm):

    class Meta:
        model = DieselFilling
        fields = ["filled_date", "litres", "tank_level_after", "running_hours", "remarks"]
        widgets = {
            "filled_date": forms.DateInput(
                attrs={"type": "date"}, format="%Y-%m-%d"
            ),
            "remarks": forms.Textarea(attrs={"rows": 3}),
        }

    def __init__(self, *args, equipment=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.equipment = equipment

    def clean_filled_date(self):
        d = self.cleaned_data["filled_date"]
        if d > timezone.localdate():
            raise forms.ValidationError("Filling date cannot be in the future.")
        return d

    def clean(self):
        cleaned = super().clean()
        if not self.equipment:
            return cleaned

        litres = cleaned.get("litres")
        level = cleaned.get("tank_level_after")
        hours = cleaned.get("running_hours")
        filled_date = cleaned.get("filled_date")
        capacity = self.equipment.tank_capacity_litres

        # Tank level checks
        if level is not None:
            if capacity and level > capacity:
                self.add_error(
                    "tank_level_after",
                    f"Tank level cannot be more than the tank capacity "
                    f"({capacity:.0f} L).",
                )
            if litres is not None and level < litres:
                self.add_error(
                    "tank_level_after",
                    "Tank level after filling cannot be less than the "
                    "litres you added.",
                )

        # Litres added cannot exceed the tank size
        if litres is not None and capacity and litres > capacity:
            self.add_error(
                "litres",
                f"Litres added cannot be more than the tank capacity "
                f"({capacity:.0f} L).",
            )

        # Running hours must not go backwards
        if hours is not None and filled_date:
            previous = (
                self.equipment.diesel_fills
                .filter(running_hours__isnull=False,
                        filled_date__lte=filled_date)
                .order_by("-filled_date", "-id")
                .first()
            )
            if previous and hours < previous.running_hours:
                self.add_error(
                    "running_hours",
                    f"Running hours cannot be lower than the previous "
                    f"reading ({previous.running_hours}).",
                )

        return cleaned



class EquipmentForm(forms.ModelForm):
    class Meta:
        model = Equipment
        fields = "__all__"   # replace with a list once I've seen your model

    def __init__(self, *args, sites=None, **kwargs):
        super().__init__(*args, **kwargs)
        if sites is not None:
            self.fields["site"].queryset = sites
        # Bootstrap styling, same look as your other forms
        for name, field in self.fields.items():
            if isinstance(field.widget, forms.CheckboxInput):
                field.widget.attrs["class"] = "form-check-input"
            elif isinstance(field.widget, forms.Select):
                field.widget.attrs["class"] = "form-select"
            else:
                field.widget.attrs["class"] = "form-control"



#---------------------------------------------------------------------
#Report Generation
#---------------------------------------------------------------------
# =====================================
# COMMON REPORT FILTER FORM
# =====================================

class ReportSiteFilterForm(forms.Form):

    site = forms.ModelChoiceField(
        queryset=Site.objects.none(),
        required=False,
        empty_label="All Sites",
        widget=forms.Select(
            attrs={"class": "form-select"}
        )
    )

    def __init__(self, *args, sites, **kwargs):

        super().__init__(*args, **kwargs)

        self.fields["site"].queryset = sites


# =====================================
# COMMON DATE RANGE FILTER
# =====================================

class DateRangeReportForm(ReportSiteFilterForm):

    date_from = forms.DateField(
        widget=forms.DateInput(
            format="%Y-%m-%d",
            attrs={
                "type": "date",
                "class": "form-control"
            }
        )
    )

    date_to = forms.DateField(
        widget=forms.DateInput(
            format="%Y-%m-%d",
            attrs={
                "type": "date",
                "class": "form-control"
            }
        )
    )

    def clean(self):

        cleaned_data = super().clean()

        date_from = cleaned_data.get("date_from")
        date_to = cleaned_data.get("date_to")

        if date_from and date_to:

            if date_from > date_to:

                self.add_error(
                    "date_to",
                    "Invalid date range."
                )

        return cleaned_data


# =====================================
# MAINTENANCE REPORT FILTER
# =====================================

class MaintenanceReportFilterForm(DateRangeReportForm):

    status = forms.ChoiceField(
        required=False,
        choices=[
            ("", "All Statuses"),
            ("on_time", "On Time"),
            ("late", "Late"),
        ],
        widget=forms.Select(
            attrs={"class": "form-select"}
        )
    )


# =====================================
# EQUIPMENT REPORT FILTER
# =====================================

class EquipmentReportFilterForm(ReportSiteFilterForm):

    eq_type = forms.ChoiceField(
        required=False,
        choices=[
            ("", "All Equipment Types"),
            *Equipment.TYPES
        ],
        widget=forms.Select(
            attrs={"class": "form-select"}
        )
    )