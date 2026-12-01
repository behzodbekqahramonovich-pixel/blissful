"""
Turar joylarni (internetda yo'q hostel va mehmon uylari) CSV dan yuklash.

    python manage.py import_stays stays.csv

CSV: city,hotel_name,stars,price_per_night_usd,address,phone,latitude,longitude,verified_at
     city = IATA kodi yoki name_uz; stars: 1 = hostel / mehmon uyi, 2-5 = yulduz;
     latitude, longitude, verified_at (YYYY-MM-DD) bo'sh bo'lishi mumkin.
Namuna: fixtures/stays.example.csv
Shahar + nom bo'yicha mavjud yozuv yangilanadi (update_or_create), o'chirilmaydi.
"""
import csv

from django.core.management.base import BaseCommand
from django.db import transaction

from apps.destinations.management.commands.import_transport import find_city
from apps.pricing.models import HotelPrice


class Command(BaseCommand):
    help = "Turar joylarni CSV dan yuklaydi"

    def add_arguments(self, parser):
        parser.add_argument('csv_path')

    @transaction.atomic  # bitta qator xato bo'lsa hech narsa yozilmaydi
    def handle(self, *args, **opts):
        created = updated = 0
        with open(opts['csv_path'], encoding='utf-8-sig') as f:  # utf-8-sig: Excel saqlagan fayl ham o'qiladi
            for row in csv.DictReader(f):
                stay, was_created = HotelPrice.objects.update_or_create(
                    city=find_city(row['city'].strip()), hotel_name=row['hotel_name'].strip(),
                    defaults=dict(
                        stars=int(row['stars']), price_per_night_usd=row['price_per_night_usd'],
                        address=row['address'].strip(), phone=row['phone'].strip(),
                        latitude=row['latitude'] or None, longitude=row['longitude'] or None,
                        verified_at=row['verified_at'] or None, status='approved',
                    ),
                )
                stay.full_clean()  # yulduz 1-5, koordinata va sana formati
                created += was_created
                updated += not was_created
        self.stdout.write(self.style.SUCCESS(f"Turar joylar: +{created} yangi, {updated} yangilandi."))
