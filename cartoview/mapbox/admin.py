from django.contrib import admin
from .models import Hydrometric, Watershed, Island, Station, TimeSeries


class HydrometricAdmin(admin.ModelAdmin):
    list_display = ('name', 'number')


class WatershedAdmin(admin.ModelAdmin):
    list_display = ('name', 'number', 'area')


class IslandAdmin(admin.ModelAdmin):
    list_display = ('name',)


class StationAdmin(admin.ModelAdmin):
    list_display = ('name', 'number', 'station_type', 'x', 'y', 'zone', 'elevation', 'toc', 'depth', 'hydrometric', 'island', 'watershed')


class TimeSeriesAdmin(admin.ModelAdmin):
    list_display = ('station', 'date', 'hour', 'value')


admin.site.register(Hydrometric, HydrometricAdmin)
admin.site.register(Watershed, WatershedAdmin)
admin.site.register(Island, IslandAdmin)
admin.site.register(Station, StationAdmin)
admin.site.register(TimeSeries, TimeSeriesAdmin)
