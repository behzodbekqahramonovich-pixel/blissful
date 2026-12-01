from datetime import date

from rest_framework import viewsets, filters
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from django.contrib.auth.models import User
from django.db.models import Count, Min
from apps.authentication.middleware import JWTAuthentication
from .models import FlightPrice, HotelPrice
from .serializers import FlightPriceSerializer, HotelPriceSerializer, MyStaySerializer
from apps.destinations.models import City


class FlightPriceViewSet(viewsets.ReadOnlyModelViewSet):
    """Parvoz narxlari API"""
    queryset = FlightPrice.objects.select_related('origin', 'destination').all()
    serializer_class = FlightPriceSerializer
    filter_backends = [filters.SearchFilter]
    search_fields = ['airline', 'origin__name_uz', 'destination__name_uz']

    @action(detail=False, methods=['get'])
    def search(self, request):
        """Parvoz qidirish"""
        origin = request.query_params.get('origin')
        destination = request.query_params.get('destination')
        date = request.query_params.get('date')

        flights = self.get_queryset()
        if origin:
            flights = flights.filter(origin__iata_code=origin)
        if destination:
            flights = flights.filter(destination__iata_code=destination)
        if date:
            flights = flights.filter(departure_date=date)

        serializer = self.get_serializer(flights[:20], many=True)
        return Response(serializer.data)


class HotelPriceViewSet(viewsets.ReadOnlyModelViewSet):
    """Mehmonxona narxlari API"""
    queryset = HotelPrice.objects.select_related('city', 'submitted_by__profile').filter(status='approved')
    serializer_class = HotelPriceSerializer
    filter_backends = [filters.SearchFilter]
    search_fields = ['hotel_name', 'city__name_uz']

    @action(detail=False, methods=['get'])
    def search(self, request):
        """Mehmonxona qidirish"""
        city = request.query_params.get('city')
        city_id = request.query_params.get('city_id')  # aeroportsiz shaharlar uchun (IATA yo'q)
        stars = request.query_params.get('stars')
        date = request.query_params.get('date')

        hotels = self.get_queryset()
        if city:
            hotels = hotels.filter(city__iata_code=city)
        if city_id and city_id.isdigit():
            hotels = hotels.filter(city_id=city_id)
        if stars:
            hotels = hotels.filter(stars__gte=int(stars))
        if date:
            hotels = hotels.filter(checkin_date=date)

        serializer = self.get_serializer(hotels[:20], many=True)
        return Response(serializer.data)


class MyStayViewSet(viewsets.ModelViewSet):
    """Foydalanuvchi (joy egasi yoki sayohatchi) taklif qilgan turar joylar.
    Har bir yangi yoki tahrirlangan taklif admin tasdiqlamaguncha saytda ko'rinmaydi."""
    serializer_class = MyStaySerializer
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated]
    pagination_class = None
    MAX_PENDING = 20  # bitta hisobdan spam bo'lmasin
    # Bonus: ball faqat tasdiqlangan joylardan hisoblanadi (alohida jadval yo'q), shuning uchun
    # rad etilgan yoki o'chirilgan joyning bali o'z-o'zidan yo'qoladi
    POINTS_PER_STAY = 10
    BADGE_AT = 5  # shuncha tasdiqlangan joydan keyin "Mahalliy bilimdon" belgisi

    def get_queryset(self):
        return HotelPrice.objects.filter(submitted_by=self.request.user).select_related('city').order_by('-id')

    def perform_create(self, serializer):
        if self.get_queryset().filter(status='pending').count() >= self.MAX_PENDING:
            raise ValidationError({'error': "Tekshiruvda juda ko'p taklifingiz bor. Tasdiqlanishini kuting."})
        serializer.save(submitted_by=self.request.user, status='pending', verified_at=date.today())

    def perform_update(self, serializer):
        serializer.save(status='pending', verified_at=date.today())

    def _score(self, approved):
        return {'approved': approved, 'points': approved * self.POINTS_PER_STAY, 'badge': approved >= self.BADGE_AT}

    @action(detail=False, methods=['get'])
    def contributors(self, request):
        """Mening balim va eng ko'p tasdiqlangan joy qo'shgan 5 ta foydalanuvchi/agentlik"""
        rows = list(HotelPrice.objects.filter(status='approved', submitted_by__isnull=False)
                    .values('submitted_by').annotate(n=Count('id')).order_by('-n', 'submitted_by')[:5])
        users = User.objects.select_related('profile').in_bulk([r['submitted_by'] for r in rows])
        top = []
        for r in rows:
            user = users[r['submitted_by']]
            profile = getattr(user, 'profile', None)
            agency = profile.agency_name if profile and profile.role == 'agency' else None
            top.append({'name': agency or user.first_name or user.username, 'is_agency': bool(agency),
                        **self._score(r['n'])})
        mine = self.get_queryset().filter(status='approved').count()
        return Response({'me': {**self._score(mine), 'badge_at': self.BADGE_AT}, 'top': top})


class PriceMatrixViewSet(viewsets.ViewSet):
    """Narxlar matritsasi"""

    def list(self, request):
        """Barcha yo'nalishlar bo'yicha eng arzon narxlar"""
        cities = City.objects.filter(is_hub=True).values_list('iata_code', flat=True)

        cheapest = {
            (r['origin__iata_code'], r['destination__iata_code']): float(r['p'])
            for r in FlightPrice.objects.filter(origin__is_hub=True, destination__is_hub=True)
            .values('origin__iata_code', 'destination__iata_code').annotate(p=Min('price_usd'))
        }
        matrix = {o: {d: cheapest.get((o, d)) for d in cities if d != o} for o in cities}
        return Response(matrix)
