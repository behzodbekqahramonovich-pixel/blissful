from django.conf import settings
from django.db import models
from apps.destinations.models import City


class FlightPrice(models.Model):
    """Parvoz narxi modeli"""
    origin = models.ForeignKey(
        City,
        on_delete=models.CASCADE,
        related_name='departures',
        verbose_name="Qayerdan"
    )
    destination = models.ForeignKey(
        City,
        on_delete=models.CASCADE,
        related_name='arrivals',
        verbose_name="Qayerga"
    )
    price_usd = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        verbose_name="Narx (USD)"
    )
    airline = models.CharField(max_length=100, verbose_name="Aviakompaniya")
    flight_duration_minutes = models.IntegerField(verbose_name="Davomiylik (daqiqa)")
    departure_date = models.DateField(verbose_name="Uchish sanasi")
    departure_time = models.TimeField(null=True, blank=True, verbose_name="Uchish vaqti")
    arrival_time = models.TimeField(null=True, blank=True, verbose_name="Qo'nish vaqti")
    is_roundtrip = models.BooleanField(default=False, verbose_name="Borib-qaytish")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Parvoz narxi"
        verbose_name_plural = "Parvoz narxlari"
        ordering = ['price_usd']

    def __str__(self):
        return f"{self.origin.iata_code} -> {self.destination.iata_code}: ${self.price_usd}"


class HotelPrice(models.Model):
    """Mehmonxona narxi modeli"""
    STAR_CHOICES = [
        (1, 'Hostel / mehmon uyi'),
        (2, '2 yulduz'),
        (3, '3 yulduz'),
        (4, '4 yulduz'),
        (5, '5 yulduz'),
    ]

    STATUS_CHOICES = [
        ('approved', 'Tasdiqlangan'),
        ('pending', 'Tekshiruvda'),
        ('rejected', 'Rad etilgan'),
    ]

    city = models.ForeignKey(
        City,
        on_delete=models.CASCADE,
        related_name='hotels',
        verbose_name="Shahar"
    )
    hotel_name = models.CharField(max_length=200, verbose_name="Mehmonxona nomi")
    stars = models.IntegerField(choices=STAR_CHOICES, verbose_name="Yulduzlar")
    price_per_night_usd = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        verbose_name="Kechalik narx (USD)"
    )
    rating = models.DecimalField(
        max_digits=3,
        decimal_places=1,
        default=8.0,
        verbose_name="Reyting"
    )
    # Bo'sh = aniq sanaga bog'lanmagan odatdagi narx (internetda yo'q, qo'lda kiritilgan joylar)
    checkin_date = models.DateField(null=True, blank=True, verbose_name="Kirish sanasi")
    image_url = models.URLField(blank=True, null=True, verbose_name="Rasm URL")
    address = models.CharField(max_length=300, blank=True, verbose_name="Manzil")
    # Saytda hammaga ko'rinadi - egasining roziligi bilan kiritiladi
    phone = models.CharField(max_length=50, blank=True, verbose_name="Telefon / Telegram")
    latitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True, verbose_name="Kenglik")
    longitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True, verbose_name="Uzunlik")
    verified_at = models.DateField(null=True, blank=True, verbose_name="Narx tekshirilgan sana")
    # Foydalanuvchi (joy egasi yoki sayohatchi) taklifi 'pending' bo'lib tushadi; saytda va
    # marshrut hisobida faqat 'approved' ishlatiladi
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='approved', db_index=True,
                              verbose_name="Holat")
    submitted_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL,
                                     related_name='stays', verbose_name="Kim kiritgan")
    is_owner = models.BooleanField(default=False, verbose_name="Kirituvchi joy egasi")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Mehmonxona narxi"
        verbose_name_plural = "Mehmonxona narxlari"
        ordering = ['price_per_night_usd']

    def __str__(self):
        return f"{self.hotel_name} ({self.city.name_uz}): ${self.price_per_night_usd}/kecha"

