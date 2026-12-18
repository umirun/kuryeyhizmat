from django.contrib import admin

from .models import Branch, Parcel, StatusEvent


@admin.register(Branch)
class BranchAdmin(admin.ModelAdmin):
    list_display = ("name", "city", "opens", "closes", "is_active")
    list_filter = ("city", "is_active")


class StatusEventInline(admin.TabularInline):
    model = StatusEvent
    extra = 0


@admin.register(Parcel)
class ParcelAdmin(admin.ModelAdmin):
    list_display = ("tracking_code", "sender", "from_branch", "to_branch", "status", "price")
    list_filter = ("status",)
    search_fields = ("tracking_code", "receiver_name")
    readonly_fields = ("tracking_code", "price")
    inlines = [StatusEventInline]
