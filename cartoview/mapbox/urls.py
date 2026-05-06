from django.urls import path
from .views import MapboxView, StationUploadFileView, TimeSeriesUploadFileView, MapboxViewForAjax


urlpatterns = [
    path('', MapboxView.as_view(), name='mapbox'),
    path('get-time-series-datatable', MapboxViewForAjax.getTimeSeriesDatatable, name='get-time-series-datatable'),
    path('get-filter-time-series-datatable', MapboxViewForAjax.getFilterTimeSeriesDatatable, name='get-filter-time-series-datatable'),
    path('mapbox-view', MapboxViewForAjax.as_view(), name='mapbox-view'),
    path('get-time-series-graph', MapboxView.getTimeSeriesGraphOfPoint , name='get-time-series-graph'),
    path('get-monthly-mean-graph', MapboxView.getMonthlyMeanGraphOfPoint , name='get-monthly-mean-graph'),
    path('get-monthly-data-summary-table', MapboxView.getMonthlyDataSummaryTable , name='get-monthly-data-summary-table'),
    path('get-stations-table', MapboxView.getStationsTable , name='get-stations-table'),
    path('get-compare-stations-graph', MapboxView.getCompareStationsGraph , name='get-compare-stations-graph'),
    path('upload-stations/', StationUploadFileView.as_view(), name='mapbox_station_upload_file_view'),
    path('time_series_upload_file', TimeSeriesUploadFileView.as_view(), name='mapbox_time_series_upload_file')
]
