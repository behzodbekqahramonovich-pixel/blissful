from rest_framework import serializers
from .models import FlightPrice, HotelPrice


class FlightPriceSerializer(serializers.ModelSerializer):
    """Parvoz narxi serializeri"""
    origin_name = serializers.CharField(source='origin.name_uz', read_only=True)
    origin_code = serializers.CharField(source='origin.iata_code', read_only=True)
    destination_name = serializers.CharField(source='destination.name_uz', read_only=True)
    destination_code = serializers.CharField(source='destination.iata_code', read_only=True)
    duration_formatted = serializers.SerializerMethodField()

    class Meta:
        model = FlightPrice
        fields = [
            'id', 'origin', 'destination', 'origin_name', 'origin_code',
            'destination_name', 'destination_code', 'price_usd', 'airline',
            'flight_duration_minutes', 'duration_formatted', 'departure_date',
            'departure_time', 'arrival_time', 'is_roundtrip'
        ]

    def get_duration_formatted(self, obj):
        hours = obj.flight_duration_minutes // 60
        minutes = obj.flight_duration_minutes % 60
        return f"{hours}s {minutes}d"


class HotelPriceSerializer(serializers.ModelSerializer):
    """Mehmonxona narxi serializeri"""
    city_name = serializers.CharField(source='city.name_uz', read_only=True)
    stars_display = serializers.SerializerMethodField()
    agency_name = serializers.SerializerMethodField()

    class Meta:
        model = HotelPrice
        fields = [
            'id', 'city', 'city_name', 'hotel_name', 'stars', 'is_owner', 'agency_name',
            'stars_display', 'price_per_night_usd', 'rating',
            'checkin_date', 'image_url',
            'address', 'phone', 'latitude', 'longitude', 'verified_at'
        ]

    def get_stars_display(self, obj):
        return '⭐' * obj.stars

    def get_agency_name(self, obj):
        # Joyni tur agentligi qo'shgan bo'lsa, uning nomi (agentlik uchun bonus - ko'rinish)
        profile = getattr(obj.submitted_by, 'profile', None)
        return profile.agency_name if profile and profile.role == 'agency' else None


class MyStaySerializer(serializers.ModelSerializer):
    """Foydalanuvchi taklifi: holatni (status) faqat admin o'zgartiradi"""
    city_name = serializers.CharField(source='city.name_uz', read_only=True)
    status_display = serializers.CharField(source='get_status_display', read_only=True)

    class Meta:
        model = HotelPrice
        fields = [
            'id', 'city', 'city_name', 'hotel_name', 'stars', 'price_per_night_usd',
            'address', 'phone', 'latitude', 'longitude', 'is_owner',
            'status', 'status_display', 'verified_at'
        ]
        read_only_fields = ['status', 'verified_at']
        extra_kwargs = {
            'price_per_night_usd': {'min_value': 1, 'max_value': 10000},
            'latitude': {'min_value': -90, 'max_value': 90},
            'longitude': {'min_value': -180, 'max_value': 180},
        }

    def validate(self, data):
        # Manzilsiz va aloqasiz joyni sayohatchi topa olmaydi
        instance = self.instance
        address = data.get('address', instance.address if instance else '')
        phone = data.get('phone', instance.phone if instance else '')
        if not (address.strip() or phone.strip()):
            raise serializers.ValidationError({'address': "Manzil yoki telefondan kamida bittasini kiriting."})
        return data
