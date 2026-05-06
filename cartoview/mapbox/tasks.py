import os
import csv
import logging
from celery import shared_task
from django.db import IntegrityError
from .models import Hydrometric, Watershed, Island, Station, TimeSeries
from datetime import datetime


@shared_task
def process_staions_upload_csv(file_name):
    upload_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'static/upload')
    file_path = os.path.join(upload_dir, file_name)
    # Open the CSV file and read the data
    with open(file_path, 'r') as f:
        reader = csv.DictReader(f)
        for row in reader:
            logging.warning("Row:")
            logging.warning(row)
            try:

                try:
                    # Create a new Hydrometric object if it doesn't already exist
                    hydrometric, hydrometric_created = Hydrometric.objects.get_or_create(
                        name=row['Hydrometric Name'] or ' ',
                        number=row['Hydrometric No'] or 0.00,
                    )
                    logging.warning("hydrometric, created")
                    logging.warning(hydrometric)
                    logging.warning(hydrometric.__dict__)
                except Exception as e:
                    logging.error(f"Failed to create Hydrometic: {e}")
                    return {'value':False,'row':reader.line_num}

                try:
                    # Create a new Watershed object if it doesn't already exist
                    watershed, watershed_created = Watershed.objects.get_or_create(
                        name=row['Watershed Name'] or ' ',
                        number=row['Watershed Number'] or 0,
                        area=row['Watershed Area'] or 0.00
                    )
                    logging.warning("watershed, created")
                    logging.warning(watershed)
                    logging.warning(watershed.__dict__)
                except Exception as e:
                    logging.error(f"Failed to create Watershed: {e}")
                    return {'value':False,'row':reader.line_num}

                try:
                    # Create a new Island object if it doesn't already exist
                    island, island_created = Island.objects.get_or_create(
                        name=row['Island']
                    )
                    logging.warning("island created")
                    logging.warning(island)
                    logging.warning(island.__dict__)
                except Exception as e:
                    logging.error(f"Failed to create Island: {e}")
                    return {'value':False,'row':reader.line_num}

                try:
                    # Create a new Station object
                    station, station_created = Station.objects.get_or_create(
                        name=row['Station Name'],
                        number=row['Index No'],
                        x=row['X'] or 0,
                        y=row['Y'] or 0,
                        zone=row['Zone'],
                        elevation=row['Elevation'] or 0.00,
                        toc=row['TOC'] or 0,
                        depth=row['Depth'] or 0,                        
                        station_type=row['Parameter Type'],
                        hydrometric=hydrometric,
                        island=island,
                        watershed=watershed or 0
                    )
                    logging.warning("Station created")
                    logging.warning(station)
                    #logging.warning(station.__dict__)
                except Exception as e:
                    logging.error(f"Failed to create Station: {e}")
                    return {'value':False,'row':reader.line_num}

            except IntegrityError as e:
                # Handle the exception, for example by logging an error message
                logging.error(f"Failed to create Station: {e}")
                return {'value':False,'row':'null'}

    return {'value':True,'row':'null'}
    
@shared_task
def process_time_series_csv(csv_file):
    upload_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'static/upload')
    file_path = os.path.join(upload_dir, csv_file)
    with open(file_path, 'r') as f:
        reader = csv.DictReader(f)
        for row in reader:
                
            try:
                index_no= row['Index No']
            except ValueError:
                index_no = 0
            except Exception as e:
                logging.error(f"Failed to create Time series: {e}")
                return {'value':False,'row':reader.line_num}

            try:
                obj = Station.objects.get(name=row['Station Name'],station_type=row['Parameter Type'])
            except Exception as e:
                logging.error(f"Failed to get Station: {e}")
                return {'value':False,'row':reader.line_num}

            try:
                formatted_date = datetime.strptime(row['Date'], '%m/%d/%Y')
            
                hour = row['Time'].split(':')
                hour = int(hour[0])
            except ValueError:
                hour = 0
            except Exception as e:
                logging.error(f"Failed to create  Time Series: {e}")
                return {'value':False,'row':reader.line_num}

            try:
                value_check = row['Value']
                value_check = float(value_check)
            except ValueError:
                value_check = 0
            except Exception as e:
                logging.error(f"Failed to create Time Series: {e}")
                return {'value':False,'row':reader.line_num}

            try:
                station_type = row['Parameter Type']
            except Exception as e:
                logging.error(f"Failed to create Time Series: {e}")
                return {'value':False,'row':reader.line_num}

            try:
                estimated = int(row['Estimated'])
            except ValueError:
                estimated = 0
            except Exception as e:
                logging.error(f"Failed to create Time Series: {e}")
                return {'value':False,'row':reader.line_num}

            try:
                unit = row['Unit']
            except Exception as e:
                logging.error(f"Failed to create Time Series: {e}")
                return {'value':False,'row':reader.line_num}

            try:
                sample_id = row['Sample ID']
            except Exception as e:
                logging.error(f"Failed to create Time Series: {e}")
                return {'value':False,'row':reader.line_num}

            try:
                lab_id = row['Lab ID']
            except Exception as e:
                logging.error(f"Failed to create Time Series: {e}")
                return {'value':False,'row':reader.line_num}

            try:
                chemical_name = row['Chemical Name']
            except Exception as e:
                logging.error(f"Failed to create Time Series: {e}")
                return {'value':False,'row':reader.line_num}

            try:
                screen_id = row['Screen ID']
            except Exception as e:
                logging.error(f"Failed to create Time Series: {e}")
                return {'value':False,'row':reader.line_num}

            try:
                remarks = row['Remarks']
            except Exception as e:
                logging.error(f"Failed to create time Series: {e}")
                return {'value':False,'row':reader.line_num}

            try:
                
                time_series,timeseries_created= TimeSeries.objects.get_or_create(

                    index_no = index_no,
                    station = obj ,
                    date = formatted_date ,
                    hour = hour ,
                    value = value_check ,
                    station_type = station_type ,
                    estimated= estimated ,
                    unit= unit ,
                    sample_id= sample_id ,
                    lab_id= lab_id ,
                    chemical_name= chemical_name ,
                    screen_id= screen_id ,
                    remarks= remarks ,

                )
                if time_series.index_no != index_no or time_series.value != value_check or time_series.estimated != estimated \
                        or time_series.unit != unit or time_series.sample_id != sample_id \
                        or time_series.lab_id != lab_id or time_series.chemical_name != chemical_name \
                        or time_series.screen_id != screen_id or time_series.remarks != remarks:
                    time_series.index_no = index_no
                    time_series.value = value_check
                    time_series.estimated = estimated
                    time_series.unit = unit
                    time_series.sample_id = sample_id 
                    time_series.lab_id = lab_id
                    time_series.chemical_name = chemical_name
                    time_series.screen_id = screen_id
                    time_series.remarks = remarks
                    time_series.save()

            except Exception as e:
                logging.error(f"Failed to create Time Series: {e}")
                return {'value':False,'row':'null'}
            
    return {'value':True,'row':'null'}