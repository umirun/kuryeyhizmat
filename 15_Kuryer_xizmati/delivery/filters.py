import django_filters as filters

from .models import Branch


class BranchFilter(filters.FilterSet):
    city = filters.CharFilter(field_name="city", lookup_expr="iexact", label="Shahar")
    open_now = filters.BooleanFilter(method="filter_open_now", label="Hozir ochiq")

    class Meta:
        model = Branch
        fields = ["is_active"]

    def filter_open_now(self, queryset, name, value):
        open_ids = Branch.objects.open_now().values("pk")
        return queryset.filter(pk__in=open_ids) if value else queryset.exclude(pk__in=open_ids)
