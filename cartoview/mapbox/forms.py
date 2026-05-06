from django import forms
from django.core.files.uploadedfile import TemporaryUploadedFile


class StationFileUploadForm(forms.Form):
    file = forms.FileField()

class TimeSeriesCSVUploadForm(forms.Form):
    file = forms.FileField(widget=forms.FileInput(attrs={'accept': '.csv'}))
