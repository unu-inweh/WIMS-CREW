from django.db import models


class Hydrometric(models.Model):
    name = models.CharField(max_length=100)
    number = models.IntegerField()

    def __str__(self):
        return f"{self.name} ({self.number})"


class Watershed(models.Model):
    name = models.CharField(max_length=100)
    number = models.IntegerField()
    area = models.FloatField()

    def __str__(self):
        return f"{self.name} ({self.number})"


class Island(models.Model):
    name = models.CharField(max_length=100)

    def __str__(self):
        return self.name


class Station(models.Model):
    name = models.CharField(max_length=100)
    number = models.CharField(max_length=100)

    station_type = models.CharField(max_length=100, default="")

    x = models.FloatField()
    y = models.FloatField()
    zone = models.CharField(max_length=100)
    elevation = models.FloatField()
    toc = models.CharField(max_length=100)
    depth = models.FloatField()

    hydrometric = models.ForeignKey(Hydrometric, on_delete=models.CASCADE)
    island = models.ForeignKey(Island, on_delete=models.CASCADE)
    watershed = models.ForeignKey(Watershed, on_delete=models.CASCADE)

    def __str__(self):
        return f"{self.name} ({self.number})"


class TimeSeriesManager(models.Manager):
    def get_or_create(self, index_no,station, date, hour, value,station_type,estimated,unit,sample_id,lab_id,chemical_name,screen_id,remarks,**kwargs):
        instance_created = False
        try:
            timeSeriesObj=TimeSeries.objects.get(station=station,date=date,hour=hour,station_type=station_type)
            #timeSeriesObj=TimeSeries.objects.get(station=station)
        except Exception as e:
            timeSeriesObj = TimeSeries.objects.create(index_no=index_no,
                                                    station=station, 
                                                    date=date, 
                                                    hour=hour,
                                                    value=value,
                                                    station_type=station_type,
                                                    estimated=estimated,
                                                    unit=unit,
                                                    sample_id=sample_id,
                                                    lab_id=lab_id,
                                                    chemical_name=chemical_name,
                                                    screen_id=screen_id,
                                                    remarks=remarks)
            instance_created = True

        return timeSeriesObj, instance_created


class TimeSeries(models.Model):
    index_no = models.CharField(max_length=100,default='')
    station = models.ForeignKey(Station, on_delete=models.CASCADE)
    date = models.DateField()
    hour = models.IntegerField()
    value = models.FloatField()
    station_type = models.CharField(max_length=100,default='')
    estimated = models.IntegerField(default=0)
    unit = models.CharField(max_length=100,default='')
    sample_id = models.CharField(max_length=100,default='')
    lab_id = models.CharField(max_length=100,default='')
    chemical_name = models.CharField(max_length=100,default='')
    screen_id = models.CharField(max_length=100,default='')
    remarks = models.CharField(max_length=100,default='')

    objects = TimeSeriesManager()

    def __str__(self):
        return f"{self.station.name} ({self.date} {self.hour}:00) {self.station_type} {self.estimated} {self.unit} {self.sample_id} {self.lab_id} {self.chemical_name} {self.screen_id} {self.remarks} = {self.value}"

    class Meta:
        verbose_name = "Time Series"
        verbose_name_plural = "Time Series"