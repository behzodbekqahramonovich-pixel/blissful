import tempfile

from django.contrib.auth.models import User
from django.core.management import call_command
from django.test import TestCase
from rest_framework.test import APITestCase

from apps.authentication.views import generate_tokens
from apps.destinations.models import Country, City
from .models import FlightPrice, HotelPrice


class PriceMatrixTests(TestCase):
    def test_matrix_uses_cheapest_price_per_hub_pair(self):
        c = Country.objects.create(name='X', name_uz='X', code='XX', flag_emoji='', currency='USD')
        tas = City.objects.create(country=c, name='Tashkent', name_uz='Toshkent', iata_code='TAS', is_hub=True, latitude=0, longitude=0)
        ist = City.objects.create(country=c, name='Istanbul', name_uz='Istanbul', iata_code='IST', is_hub=True, latitude=0, longitude=0)
        for price in (300, 250):
            FlightPrice.objects.create(origin=tas, destination=ist, price_usd=price, airline='A',
                                       flight_duration_minutes=240, departure_date='2030-01-01')
        matrix = self.client.get('/api/v1/prices/matrix/').json()
        self.assertEqual(matrix['TAS']['IST'], 250.0)
        self.assertIsNone(matrix['IST']['TAS'])


class StaySearchTests(TestCase):
    def test_city_id_filter_finds_stays_in_city_without_airport(self):
        c = Country.objects.create(name='X', name_uz='X', code='XX', flag_emoji='', currency='USD')
        village = City.objects.create(country=c, name='Sentob', name_uz='Sentob', latitude=0, longitude=0)
        other = City.objects.create(country=c, name='Other', name_uz='Other', latitude=0, longitude=0)
        HotelPrice.objects.create(city=village, hotel_name='Rahima opa', stars=1, price_per_night_usd=10, phone='+998')
        HotelPrice.objects.create(city=other, hotel_name='Boshqa', stars=1, price_per_night_usd=5)
        found = self.client.get(f'/api/v1/prices/hotels/search/?city_id={village.id}').json()
        self.assertEqual([(h['hotel_name'], h['phone'], h['checkin_date']) for h in found], [('Rahima opa', '+998', None)])


class ImportStaysTests(TestCase):
    def test_csv_import_updates_instead_of_duplicating(self):
        c = Country.objects.create(name='X', name_uz='X', code='XX', flag_emoji='', currency='USD')
        City.objects.create(country=c, name='Samarkand', name_uz='Samarqand', iata_code='SKD', latitude=0, longitude=0)
        City.objects.create(country=c, name='Sentob', name_uz='Sentob', latitude=0, longitude=0)
        header = 'city,hotel_name,stars,price_per_night_usd,address,phone,latitude,longitude,verified_at\n'
        with tempfile.TemporaryDirectory() as d:
            path = f'{d}/stays.csv'
            for price in (9, 8):  # ikkinchi yuklash narxni yangilaydi
                with open(path, 'w', encoding='utf-8') as f:
                    f.write(header + f'SKD,Hovli,1,{price},Toshkent 43,+998,39.66,66.97,2030-01-01\n'
                                     f'Sentob,Rahima opa,1,10,,@rahima,,,\n')
                call_command('import_stays', path)
        self.assertEqual(HotelPrice.objects.count(), 2)
        hovli = HotelPrice.objects.get(hotel_name='Hovli')
        self.assertEqual((hovli.price_per_night_usd, hovli.status, str(hovli.verified_at)), (8, 'approved', '2030-01-01'))
        self.assertIsNone(HotelPrice.objects.get(hotel_name='Rahima opa').latitude)


class MyStayTests(APITestCase):
    url = '/api/v1/prices/my-stays/'

    def setUp(self):
        c = Country.objects.create(name='X', name_uz='X', code='XX', flag_emoji='', currency='USD')
        self.city = City.objects.create(country=c, name='Sentob', name_uz='Sentob', latitude=0, longitude=0)
        self.owner = User.objects.create_user('owner', password='pass12345')
        self.other = User.objects.create_user('other', password='pass12345')
        self.login(self.owner)

    def login(self, user):
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {generate_tokens(user)[0]}')

    def stay(self, **kw):
        return {'city': self.city.id, 'hotel_name': 'Rahima opa', 'stars': 1, 'price_per_night_usd': '10',
                'phone': '+998 90', 'is_owner': True, **kw}

    def public(self):
        return self.client.get(f'/api/v1/prices/hotels/search/?city_id={self.city.id}').json()

    def test_submission_is_hidden_until_approved_and_edit_needs_review_again(self):
        r = self.client.post(self.url, self.stay(status='approved'), format='json')  # status'ni o'zi qo'ya olmaydi
        self.assertEqual((r.status_code, r.json()['status']), (201, 'pending'), r.content)
        stay = HotelPrice.objects.get()
        self.assertEqual((stay.submitted_by, stay.is_owner), (self.owner, True))
        self.assertEqual(self.public(), [])

        HotelPrice.objects.update(status='approved')
        self.assertEqual([h['hotel_name'] for h in self.public()], ['Rahima opa'])

        r = self.client.patch(f'{self.url}{stay.id}/', {'price_per_night_usd': '12'}, format='json')
        self.assertEqual(r.json()['status'], 'pending')
        self.assertEqual(self.public(), [])

    def test_only_own_stays_and_valid_data(self):
        stay_id = self.client.post(self.url, self.stay(), format='json').json()['id']
        for bad in ({'phone': '', 'address': ''}, {'price_per_night_usd': '0'}, {'latitude': '95'}):
            self.assertEqual(self.client.post(self.url, self.stay(**bad), format='json').status_code, 400, bad)
        self.login(self.other)
        self.assertEqual(self.client.get(self.url).json(), [])
        self.assertEqual(self.client.patch(f'{self.url}{stay_id}/', {'hotel_name': 'x'}, format='json').status_code, 404)
        self.assertEqual(self.client.delete(f'{self.url}{stay_id}/').status_code, 404)
        self.client.credentials()
        self.assertEqual(self.client.post(self.url, self.stay(), format='json').status_code, 401)

    def test_admin_approves_through_admin_api(self):
        stay_id = self.client.post(self.url, self.stay(), format='json').json()['id']
        self.login(User.objects.create_user('boss', password='pass12345', is_staff=True))
        pending = self.client.get('/api/v1/admin/hotels/?status=pending').json()['results']
        self.assertEqual([(h['id'], h['submitted_by_name'], h['is_owner']) for h in pending], [(stay_id, 'owner', True)])
        r = self.client.patch(f'/api/v1/admin/hotels/{stay_id}/', {'status': 'approved'}, format='json')
        self.assertEqual(r.status_code, 200, r.content)
        self.assertEqual(len(self.public()), 1)

    def test_points_come_only_from_approved_stays_and_agency_gets_credit(self):
        self.other.profile.role, self.other.profile.agency_name = 'agency', 'Silk Tour'
        self.other.profile.save()
        for user, names in ((self.owner, 'ab'), (self.other, 'cde')):
            self.login(user)
            for name in names:
                self.client.post(self.url, self.stay(hotel_name=name, is_owner=False), format='json')
        HotelPrice.objects.exclude(hotel_name='a').update(status='approved')  # 'a' tekshiruvda qoladi
        data = self.client.get(f'{self.url}contributors/').json()  # hozir agentlik ('other') kirgan
        self.assertEqual(data['me'], {'approved': 3, 'points': 30, 'badge': False, 'badge_at': 5})
        self.assertEqual([(c['name'], c['is_agency'], c['points']) for c in data['top']],
                         [('Silk Tour', True, 30), ('owner', False, 10)])
        self.assertEqual({h['hotel_name']: h['agency_name'] for h in self.public()},
                         {'b': None, 'c': 'Silk Tour', 'd': 'Silk Tour', 'e': 'Silk Tour'})
