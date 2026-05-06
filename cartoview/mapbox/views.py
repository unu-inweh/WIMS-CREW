import os
import json

from django.conf import settings
from django.shortcuts import render
from django.views import View
from django.http import JsonResponse

from .models import Station,TimeSeries
from .forms import StationFileUploadForm, TimeSeriesCSVUploadForm
from .tasks import process_staions_upload_csv, process_time_series_csv
from django.core.paginator import Paginator

from django.db.models.functions import Cast
from django.db.models import Count,Avg,Max,DecimalField
from django.contrib.auth.mixins import LoginRequiredMixin
from django.core import serializers
from datetime import datetime
from dateutil.relativedelta import relativedelta 
import calendar


class MapboxViewForAjax(LoginRequiredMixin, View):
    def get(self, request, *args, **kwargs):

        FILTER_PARAMETER = 'station_type'

        station_type = request.GET.get('station_type')
        if station_type:
            stations = Station.objects.filter(station_type=station_type).values()
        else:
            stations = Station.objects.all()

        stations_count = stations.count()
        stations_categories = Station.objects.values(FILTER_PARAMETER).distinct()
        points = []
        for station in stations.values():
            points.append({"number": station['number'],
                           "name": station['name'],
                           "longitude": station['x'],
                           "latitude": station['y']
                           })
        data = {
            'mapbox_access_token': settings.MAPBOX_ACCESS_TOKEN,
            'stations': list(stations),
            'stations_count': stations_count,
            'station_points': points,
            'time_series': list(stations_categories),
        }
        return JsonResponse(data)

    def getTimeSeriesDatatable(request):
        station_name = request.GET.get("station_name")
        station_type = request.GET.get("station_type")
        start_date = request.GET.get("start_date")
        end_date = request.GET.get("end_date")


        time_series_data = TimeSeries.objects.filter(station__name=station_name,
                                                     station_type=station_type,
                                                     date__gte=start_date,
                                                     date__lte=end_date
                                                     ).order_by('date')
        time_series_count = time_series_data.count()
        if(time_series_data):
            start_date_of_timeseries = time_series_data.earliest('date').date
            end_date_of_timeseries = time_series_data.latest('date').date
        else:
            start_date_of_timeseries = datetime.strptime('1900-01-01', "%Y-%m-%d") 
            end_date_of_timeseries = datetime.strptime('2100-01-01', "%Y-%m-%d") 

        data = {
            'time_series': list(time_series_data.values()),
            'time_series_count': time_series_count,
            'default_start_date': start_date_of_timeseries,
            'default_end_date': end_date_of_timeseries,
        }
        return JsonResponse(data)

    def getFilterTimeSeriesDatatable(request):
        selected_station_type = request.POST.get('station_type')
        selected_station_name = request.POST.get('station_name')
        date_start = request.POST.get('date_start')
        date_end = request.POST.get('date_end')

        time_series_data = TimeSeries.objects.filter(station_type=selected_station_type,station__name=selected_station_name,date__range=[date_start,date_end]).order_by('date')
        page_number = request.POST['page']
        paginator = Paginator(time_series_data, 10)

        time_series_page = paginator.page(page_number)
        time_series_page = time_series_page.object_list
        json_result = serializers.serialize('json', time_series_page)

        return JsonResponse(json_result, safe=False)


class MapboxView(LoginRequiredMixin, View):

    def get(self, request, *args, **kwargs):

        station_type = request.GET.get('station_type')
        if station_type:
            stations = Station.objects.filter(station_type=station_type).values()
        else:
            stations = Station.objects.filter(station_type=None).values()

        stationsCount = stations.count()

        stations_categories = Station.objects.values('station_type').distinct()

        points=[]

        for station in stations.values():
            points.append({"number":station['number'],
                           "name":station['name'],
                      "longitude":station['x'],
                      "latitude":station['y']})

        points_json=json.dumps(points)

        context = {
            'mapbox_access_token' : settings.MAPBOX_ACCESS_TOKEN,
            'stations': stations,
            'stationsCount':stationsCount,
            'points_json':points_json,
            'time_series':stations_categories,
        }

        return render(request, 'mapbox.html', context)

    def canPlotTimeSeries(station_number,station_type):

        CHECKING_PARAMETER = 'chemical_name'
        chemical_name_list = list(TimeSeries.objects.filter(station__number=station_number,station_type=station_type).values(CHECKING_PARAMETER))
        if any(item[CHECKING_PARAMETER] != '' for item in chemical_name_list):
            return False
        else:
            return True

    def getTimeSeriesGraphOfPoint(request, *args, **kwargs):

        station_number = request.POST['station-number']
        station_type = request.POST['station_type']
        can_plot_graph  = MapboxView.canPlotTimeSeries(station_number, station_type)
        timeSeriesGraphDatesString=[]
        currentDate=datetime.now().strftime("%Y-%m-%d")
        defaultStartDate=currentDate
        defaultEndDate=currentDate
        timeSeries=TimeSeries.objects.filter(station__number=request.POST['station-number'],
                                            date__range=[request.POST['date-start'],
                                            request.POST['date-end']],
                                            station_type=request.POST.get('station_type')).order_by('date','hour')
        
        if request.POST['date-start']!=request.POST['date-end']:#for all except 1 day
            timeSeriesGraphDates=list(timeSeries
                                    .filter(station__number=request.POST['station-number'])
                                    .values('date').order_by('date').annotate(value=Avg('value'))
                                    .values_list('date',flat=True)
                                    )
            timeSeriesGraphValues=list(timeSeries
                                .filter(station__number=request.POST['station-number'])
                                .values('date').order_by('date').annotate(value=Avg('value'))
                                .values_list('value',flat=True))
            
            for timeSeriesGraphDate in timeSeriesGraphDates:
                timeSeriesGraphDatesString.append(timeSeriesGraphDate.strftime('%m-%d-%Y'))
            
            if(timeSeriesGraphDatesString):    
                defaultStartDate=timeSeriesGraphDatesString[0]      #we take the starting date from the array
                defaultEndDate=timeSeriesGraphDatesString[-1]       #we take the ending date from the array
            
        else:        
            timeSeriesGraphHours=list(timeSeries
                                    .filter(station__number=request.POST['station-number'])
                                    .order_by('date','hour')
                                    .annotate(dcount=Count('date'))
                                    .values_list('hour',flat=True)
                                    )
            
            timeSeriesGraphDates=list(timeSeries
                                    .filter(station__number=request.POST['station-number'])
                                    .order_by('date','hour')
                                    .annotate(dcount=Count('date'))
                                    .values_list('date',flat=True)
                                    )
            
            timeSeriesGraphValues=list(timeSeries
                                .filter(station__number=request.POST['station-number'])
                                .order_by('date','hour')
                                .values_list('value',flat=True))
            
            for timeSeriesGraphDate in timeSeriesGraphDates:
                timeSeriesGraphDatesString.append(timeSeriesGraphDate.strftime('%m-%d-%Y'))
            
            if(timeSeriesGraphDatesString):    
                defaultStartDate=timeSeriesGraphDatesString[0]      #we take the starting date from the array
                defaultEndDate=timeSeriesGraphDatesString[-1]       #we take the ending date from the array

            timeSeriesGraphDatesString=timeSeriesGraphHours

        #here we are getting the averages for the line graph
        timeSeriesGraphValuesAverages=[0]
        for i in range(1,len(timeSeriesGraphValues),1):
            timeSeriesGraphValuesAverages.append((timeSeriesGraphValuesAverages[i-1]+timeSeriesGraphValues[i-1]))

        if(timeSeries):
            selected_station_type = timeSeries.first().station_type
            selected_station_unit = timeSeries.first().unit
        else:
            selected_station_type =''
            selected_station_unit=''

        time_series_json={"timeSeriesGraphDates":timeSeriesGraphDatesString,
                          "timeSeriesGraphValues":timeSeriesGraphValues,
                          "timeSeriesGraphValuesAverages":timeSeriesGraphValuesAverages,
                          "defaultStartDate":defaultStartDate,
                          "defaultEndDate":defaultEndDate,
                          "selectedStationType": selected_station_type,
                          "selectedStationUnit": selected_station_unit,
                          }
        if can_plot_graph:
            return JsonResponse(time_series_json)
        else:
            response_data = {'message': 'Plot cannot be generated for this time series'}
            return JsonResponse(response_data, status=400)

    def getMonthlyMeanGraphOfPoint(request, *args, **kwargs):
        date=None
        if (request.POST['year']=='None'):
            date=TimeSeries.objects.filter(station__number=request.POST['station-number'],station_type=request.POST.get('station_type')).aggregate(Max('date__year'))['date__year__max']
            if(date):
                timeSeries=TimeSeries.objects.filter(station__number=request.POST['station-number'],date__year=date.year,station_type=request.POST.get('station_type')).order_by('date','hour')
            else:
                timeSeries=TimeSeries.objects.filter(station__number=request.POST['station-number'],date__year='2000',station_type=request.POST.get('station_type')).order_by('date','hour')

        else :
            timeSeries=TimeSeries.objects.filter(station__number=request.POST['station-number'],date__year=request.POST['year'],station_type=request.POST.get('station_type')).order_by('date','hour')
               
        months=[]
        Percentiles=[]
        table=[['Months','Min','25% Quantile','Median','75% Quantile','Max']]

        for i in range(1,13):                                      #12 months per year
            timeSeriesMonthly=timeSeries.filter(date__month=i)          
            timeSeriesMonthly=timeSeriesMonthly.order_by('value')

            tenPercentileIndex=(10/100)*timeSeriesMonthly.count()
            twentyFivePercentileIndex=(25/100)*timeSeriesMonthly.count()
            fiftyPercentileIndex=(50/100)*timeSeriesMonthly.count()
            seventyFivePercentileIndex=(75/100)*timeSeriesMonthly.count()
            nintyPercentileIndex=(90/100)*timeSeriesMonthly.count()

            if(timeSeriesMonthly):
                tenPercentile=timeSeriesMonthly[int(tenPercentileIndex)]
                twentyFivePercentile=timeSeriesMonthly[int(twentyFivePercentileIndex)]
                fiftyPercentile=timeSeriesMonthly[int(fiftyPercentileIndex)]
                seventyFivePercentile=timeSeriesMonthly[int(seventyFivePercentileIndex)]
                nintyPercentile=timeSeriesMonthly[int(nintyPercentileIndex)]

                Percentiles.append(tenPercentile.value)
                Percentiles.append(twentyFivePercentile.value)
                Percentiles.append(fiftyPercentile.value)
                Percentiles.append(seventyFivePercentile.value)
                Percentiles.append(nintyPercentile.value)

                months.append(Percentiles)
                table.append([calendar.month_abbr[i]]+Percentiles)

                Percentiles=[]
                
        if(date):  
            yearStart=TimeSeries.objects.filter(station__number=request.POST['station-number'],station_type=request.POST.get('station_type')).order_by('date','hour').first().date.year
            yearEnd=TimeSeries.objects.filter(station__number=request.POST['station-number'],station_type=request.POST.get('station_type')).order_by('date','hour').last().date.year
        else:
            yearStart=2000
            yearEnd=2000
        years=[]
        for i in range(yearEnd,yearStart-1,-1):
            years.append(i)

        json={'months':months,'years':years,'table':table}

        return JsonResponse(json,safe=False)

    def getMonthlyDataSummaryTable(request, *args, **kwargs):
        date=None
        date=request.POST['year']
        if request.POST['year']=='None':
            date=TimeSeries.objects.filter(station__number=request.POST['station-number'],station_type=request.POST.get('station-type')).aggregate(Max('date__year'))['date__year__max']
            if(date):
                timeSeries=TimeSeries.objects.filter(station__number=request.POST['station-number'],date__year=date.year,station_type=request.POST.get('station-type')).order_by('date','hour')
            else:
                timeSeries=TimeSeries.objects.filter(station__number=request.POST['station-number'],date__year='2000',station_type=request.POST.get('station-type')).order_by('date','hour')

                
        else:
            timeSeries=TimeSeries.objects.filter(station__number=request.POST['station-number'],date__year=request.POST['year'],station_type=request.POST.get('station-type')).order_by('date','hour')
   
        row=[]
        table=[]

        for day in range(1,32):       #31 days
            for k in range(1,3):    #adding 'day' and 'unit' data first to the row before adding values
                if(k==1):
                    row.append(day)
                elif(k==2):  
                    if(timeSeries):  
                        row.append(timeSeries[0].unit)
                    else:
                        row.append("")
            for month in range(1,13):   #12 months
                timeSeriesDaily=list(timeSeries.filter(date__month=month,date__day=day).values('date').order_by('date').annotate(value=Cast(Avg('value'),output_field=DecimalField(max_digits=10, decimal_places=2))).values_list('value',flat=True))
 
                if not timeSeriesDaily:
                    timeSeriesDaily='-'
                else:
                    timeSeriesDaily=timeSeriesDaily[0]   
                row.append(timeSeriesDaily)
                
            table.append(row)         
            row=[]

        if(date):
            yearStart=TimeSeries.objects.filter(station__number=request.POST['station-number'],station_type=request.POST.get('station-type')).order_by('date','hour').first().date.year
            yearEnd=TimeSeries.objects.filter(station__number=request.POST['station-number'],station_type=request.POST.get('station-type')).order_by('date','hour').last().date.year
        else:
            yearStart=2000
            yearEnd=2000
        table.append(['','','','','','','','','','','','','',''])   #adding an empty row in the table

        #monthly totals
        row=['Monthly Totals','']
        for month in range (2,len(table[0])):                       #12 months, range 2 till 14 skipping 'day' and 'unit' fields
            monthlyTotals=0
           
            for day in range (0,len(table)-1):                      #31 days
                if(table[day][month]!='-'):
                    monthlyTotals+=table[day][month]

            row.append(monthlyTotals)
        table.append(row)
        
        #monthly max
        row=['Monthly Max','']
        for i in range (2,len(table[0])):                           #12 months,  range 2 till 14 skipping 'day' and 'unit' fields
            monthlyMax=0 
            for j in range (0,len(table)-2):                        #31 days
                if(table[j][i]!='-'):
                    if(table[j][i]>monthlyMax):
                        monthlyMax=table[j][i]
            if(monthlyMax==0):
                row.append('-')
            else:
                row.append(monthlyMax)
        table.append(row)

        years=[]
        for i in range(yearEnd,yearStart-1,-1):
            years.append(i)

        json={"table":table,"years":years}

        return JsonResponse(json,safe=False)   

    def getStationsTable(request):
        selected_station_type = request.POST.get('station_type')
        stations = Station.objects.filter(station_type=selected_station_type).order_by('name')
        page_number = request.POST['page']
        paginator=Paginator(stations,10)

        stationsPage = paginator.page(page_number)
        stationsPage=stationsPage.object_list
        json=serializers.serialize('json', stationsPage)

        return JsonResponse(json,safe=False)
    
    def getCompareStationsGraph(request):

        station_type = request.POST.get("stationType")

        if station_type == 'null':
            return JsonResponse({"error": "Invalid station type"}, status=400)

        stationNames=list(Station.objects.filter(number__in=request.POST.getlist('stationNumber[]'),station_type=station_type).order_by('number').values_list('name',flat=True))
        stationNumbers=list(Station.objects.filter(number__in=request.POST.getlist('stationNumber[]'),station_type=station_type).order_by('number').values_list('number',flat=True))

        data=[]
        delta = relativedelta(months=1)     #add one month to the date in the below while loop

        for i in range(0,len(stationNumbers)):
            timeSeriesGraphDates=[]
            timeSeriesGraphValues=[]

            filtered_time_series = TimeSeries.objects.filter(station_type=station_type)
            if (filtered_time_series):
                dateStart = filtered_time_series.earliest('date').date
                dateEnd = filtered_time_series.latest('date').date
            else:
                dateStart = datetime.strptime('1900-01-01', "%Y-%m-%d") 
                dateEnd =  datetime.strptime('2100-01-01', "%Y-%m-%d") 
            while dateStart <= dateEnd:
                #filtering by year
                timeSeries=list(TimeSeries.objects.filter(station__number=stationNumbers[i],date__year=dateStart.year,date__month=dateStart.month).values_list('value',flat=True))
            
                average_value=sum(timeSeries) / len(timeSeries) if timeSeries else None

                timeSeriesGraphValues.append(average_value)
                timeSeriesGraphDates.append(str(dateStart.year)+"-"+str(dateStart.month))
            
                dateStart += delta
                
            data.append([stationNames[i],timeSeriesGraphValues,timeSeriesGraphDates])

        filtered_unit = TimeSeries.objects.filter(station_type=station_type).first().unit
        
        if (filtered_unit == ''):
            compare_graph_unit =  f"{station_type}"
        else:
            compare_graph_unit = f"{station_type} ({filtered_unit})"

        json_data = {
            "data": data,
            "compare_graph_unit": compare_graph_unit
        }

        return JsonResponse(json_data,safe=False)

class StationUploadFileView(LoginRequiredMixin,View):

    template_name = 'mapbox_station_upload_file.html'
    form_class = StationFileUploadForm

    def get(self, request, *args, **kwargs):
        form = self.form_class()

        return render(request, self.template_name, {'form': form})

    def post(self, request, *args, **kwargs):
        form = self.form_class(request.POST, request.FILES)
        if form.is_valid():
            self._handle_uploaded_file(request.FILES['file'])

            # schedule the Celery task
            res = process_staions_upload_csv.delay(request.FILES['file'].name)
            if res.result['value']:
                response_data = {'status': 'success', 'message': 'File uploaded successfully'}
            else:
                message = "Error uploading file on row: " + str(res.result['row'])
                response_data = {'status': 'error', 'message': message}
        else:
            response_data = {'status': 'error', 'message': 'Error uploading file'}

        return JsonResponse(response_data)

    def _handle_uploaded_file(self, file):
        upload_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'static/upload')
        file_path = os.path.join(upload_dir, file.name)
        with open(file_path, 'wb+') as destination:
            for chunk in file.chunks():
                destination.write(chunk)

    
class TimeSeriesUploadFileView(LoginRequiredMixin,View):

    form_class = TimeSeriesCSVUploadForm

    def get(self,request):
        form = self.form_class()
        return render(request,'mapbox_time_series_upload_file.html',  {'form': form})

    def post(self, request):
        if(request.method=='POST'):
            form = TimeSeriesCSVUploadForm(request.POST, request.FILES)

            if form.is_valid():
                if request.FILES['file'].name.endswith('.csv') or request.FILES['file'].name.endswith('.CSV'):
                    self._handle_uploaded_file(request.FILES['file'])
                    res=process_time_series_csv.delay(request.FILES['file'].name)
                    
                    if res.result['value']:
                        response_data = {'status': 'success', 'message': 'File uploaded successfully'}
                    else:
                        message = "Error uploading file on row: " + str(res.result['row'])
                        response_data = {'status': 'error', 'message': message}
                else:
                    response_data = {'status': 'error', 'message': 'Please upload a CSV file'}
            else:
                response_data = {'status': 'error', 'message': 'Error uploading file'}

        return JsonResponse(response_data)
    
    def _handle_uploaded_file(self, file):
        upload_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'static/upload')
        if not os.path.exists(upload_dir):
            os.makedirs(upload_dir)
        file_path = os.path.join(upload_dir, file.name)
        with open(file_path, 'wb+') as destination:
            for chunk in file.chunks():
                destination.write(chunk)
    
    

