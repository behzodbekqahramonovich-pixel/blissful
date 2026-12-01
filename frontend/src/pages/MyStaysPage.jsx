import { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { MapContainer, TileLayer, CircleMarker, useMapEvents } from 'react-leaflet'
import clsx from 'clsx'
import { staysApi } from '../services/api'
import { TILES } from '../services/tiles'
import useCities, { position } from '../hooks/useCities'
import CityAutocomplete from '../components/CityAutocomplete'

const EMPTY = { hotel_name: '', stars: 1, price_per_night_usd: '', address: '', phone: '', is_owner: false, latitude: null, longitude: null }

const STATUS = {
  pending: 'bg-amber-100 text-amber-800',
  approved: 'bg-green-100 text-green-800',
  rejected: 'bg-red-100 text-red-800',
}

function PickPoint({ onPick }) {
  useMapEvents({ click: (e) => onPick(e.latlng) })
  return null
}

// Joy egasi yoki sayohatchi turar joy taklif qiladi; admin tasdiqlagach saytda chiqadi
function MyStaysPage() {
  const queryClient = useQueryClient()
  const { cities } = useCities()
  const [city, setCity] = useState(null)
  const [form, setForm] = useState(EMPTY)
  const [editing, setEditing] = useState(null)

  const mine = useQuery({ queryKey: ['myStays'], queryFn: staysApi.mine })
  const score = useQuery({ queryKey: ['contributors'], queryFn: staysApi.contributors }).data?.me
  const done = () => {
    queryClient.invalidateQueries({ queryKey: ['myStays'] })
    queryClient.invalidateQueries({ queryKey: ['contributors'] })
    setForm(EMPTY)
    setCity(null)
    setEditing(null)
  }
  const save = useMutation({
    mutationFn: (data) => (editing ? staysApi.update(editing, data) : staysApi.create(data)),
    onSuccess: done,
  })
  const remove = useMutation({ mutationFn: staysApi.remove, onSuccess: done })

  const set = (name) => (e) => setForm((f) => ({ ...f, [name]: e.target.type === 'checkbox' ? e.target.checked : e.target.value }))
  // Autocomplete koordinatasiz qaytaradi - xarita markazi uchun to'liq shaharni ro'yxatdan olamiz
  const fullCity = city && (cities.find((c) => c.id === city.id) || city)
  const point = form.latitude && [Number(form.latitude), Number(form.longitude)]

  const submit = (e) => {
    e.preventDefault()
    save.mutate({ ...form, city: city.id })
  }
  const edit = (s) => {
    setEditing(s.id)
    setCity(cities.find((c) => c.id === s.city) || { id: s.city, name_uz: s.city_name })
    setForm({ ...EMPTY, ...s })
    window.scrollTo({ top: 0, behavior: 'smooth' })
  }

  const errors = save.error?.response?.data
  const errorText = errors && typeof errors === 'object' ? Object.values(errors).flat().join(' ') : save.error && 'Saqlab bo\'lmadi. Qayta urinib ko\'ring.'

  return (
    <div className="max-w-3xl mx-auto px-4 py-8 space-y-8">
      <div>
        <h1 className="text-2xl font-bold text-gray-900">🛏 Turar joy qo'shish</h1>
        <p className="text-gray-600 mt-1">
          Internetda yo'q arzon hostel yoki mehmon uyini bilasizmi yoki o'zingiz egasimisiz? Shu yerda qo'shing.
          Tekshiruvdan o'tgach, u xaritada va sayohat narxlarida chiqadi.
        </p>
      </div>

      {score && (
        <div className="bg-amber-50 border border-amber-200 rounded-2xl p-4 text-sm text-gray-800">
          <div className="text-lg font-bold text-amber-800">
            ⭐ {score.points} ball {score.badge && '· 🏅 Mahalliy bilimdon'}
          </div>
          <p>
            {score.approved} ta tasdiqlangan joy. Har bir tasdiqlangan joy uchun ball beriladi
            {!score.badge && `; yana ${score.badge_at - score.approved} ta joydan keyin "Mahalliy bilimdon" belgisini olasiz`}.
          </p>
        </div>
      )}

      <form onSubmit={submit} className="bg-white rounded-2xl shadow p-5 space-y-4">
        <h2 className="font-semibold text-gray-900">{editing ? 'Taklifni tahrirlash' : 'Yangi taklif'}</h2>
        <div className="grid sm:grid-cols-2 gap-4">
          <div>
            <span className="label">Shahar *</span>
            <CityAutocomplete value={city} onChange={setCity} placeholder="Shahar tanlang" />
          </div>
          <label className="block">
            <span className="label">Joy nomi *</span>
            <input className="input" value={form.hotel_name} onChange={set('hotel_name')} required maxLength={200}
              placeholder="Rahima opa mehmon uyi" />
          </label>
          <label className="block">
            <span className="label">Turi *</span>
            <select className="input" value={form.stars} onChange={set('stars')}>
              <option value={1}>Hostel / mehmon uyi</option>
              {[2, 3, 4, 5].map((n) => <option key={n} value={n}>{n} yulduzli mehmonxona</option>)}
            </select>
          </label>
          <label className="block">
            <span className="label">Bir kecha narxi (USD) *</span>
            <input type="number" className="input" value={form.price_per_night_usd} onChange={set('price_per_night_usd')}
              required min="1" max="10000" step="0.01" placeholder="10" />
          </label>
          <label className="block">
            <span className="label">Manzil</span>
            <input className="input" value={form.address} onChange={set('address')} maxLength={300}
              placeholder="Registon ko'chasi 12" />
          </label>
          <label className="block">
            <span className="label">Telefon yoki Telegram</span>
            <input className="input" value={form.phone} onChange={set('phone')} maxLength={50}
              placeholder="+998 90 123 45 67" />
          </label>
        </div>
        <p className="text-xs text-gray-500">
          Manzil yoki telefondan kamida bittasi kerak. Telefon saytda boshqa foydalanuvchilarga ko'rinadi —
          faqat egasi rozi bo'lgan raqamni yozing.
        </p>

        <label className="flex items-center gap-2 text-sm text-gray-700">
          <input type="checkbox" checked={form.is_owner} onChange={set('is_owner')} />
          Men shu joyning egasiman (yoki vakiliman)
        </label>

        {fullCity?.latitude && (
          <div>
            <span className="label">Xaritadagi o'rni (ixtiyoriy)</span>
            <p className="text-xs text-gray-500 mb-2">
              Joy turgan nuqtani xaritada bosing — shunda sayohatchilarga yo'l ko'rsatiladi.
              {point && ' Nuqta belgilandi.'}
            </p>
            {/* key: shahar almashganda xarita yangi markazga qayta quriladi; isolate: Leaflet qatlamlari header ustiga chiqmasin */}
            <div className="isolate h-64 rounded-xl overflow-hidden border border-gray-200">
              <MapContainer key={fullCity.id} center={point || position(fullCity)} zoom={13} className="h-full w-full">
                <TileLayer {...TILES} />
                <PickPoint onPick={({ lat, lng }) => setForm((f) => ({ ...f, latitude: lat.toFixed(6), longitude: lng.toFixed(6) }))} />
                {point && (
                  <CircleMarker center={point} radius={10}
                    pathOptions={{ color: '#fff', weight: 3, fillColor: '#059669', fillOpacity: 1 }} />
                )}
              </MapContainer>
            </div>
          </div>
        )}

        {errorText && <div className="p-3 bg-red-50 text-red-600 text-sm rounded-lg" role="alert">{errorText}</div>}

        <div className="flex gap-3">
          <button type="submit" className="btn btn-primary disabled:opacity-50" disabled={!city || save.isPending}>
            {save.isPending ? 'Yuborilmoqda...' : editing ? 'Saqlash' : 'Tekshiruvga yuborish'}
          </button>
          {editing && <button type="button" className="btn btn-secondary" onClick={done}>Bekor qilish</button>}
        </div>
      </form>

      <section className="space-y-3">
        <h2 className="font-semibold text-gray-900">Mening takliflarim</h2>
        {mine.isLoading && <p className="text-sm text-gray-500">Yuklanmoqda...</p>}
        {mine.isError && <p className="text-sm text-red-600" role="alert">Takliflarni yuklab bo'lmadi.</p>}
        {mine.data?.length === 0 && <p className="text-sm text-gray-600">Hali taklif yo'q.</p>}
        {mine.data?.map((s) => (
          <div key={s.id} className="bg-white rounded-xl shadow-sm p-4 flex flex-wrap items-center justify-between gap-3">
            <div className="min-w-0">
              <div className="font-medium text-gray-900">{s.hotel_name} · {s.city_name}</div>
              <div className="text-sm text-gray-600">
                {[`$${Number(s.price_per_night_usd).toFixed(0)}/kecha`, s.address, s.phone].filter(Boolean).join(' · ')}
              </div>
            </div>
            <div className="flex items-center gap-3 text-sm">
              <span className={clsx('px-2 py-1 rounded-full font-medium', STATUS[s.status])}>{s.status_display}</span>
              <button type="button" className="text-primary-600 hover:underline" onClick={() => edit(s)}>Tahrirlash</button>
              <button type="button" className="text-red-600 hover:underline" disabled={remove.isPending}
                onClick={() => window.confirm(`"${s.hotel_name}" taklifini o'chirasizmi?`) && remove.mutate(s.id)}>
                O'chirish
              </button>
            </div>
          </div>
        ))}
        <p className="text-xs text-gray-500">Tahrirlangan taklif qayta tekshiruvga tushadi va tasdiqlanguncha saytda ko'rinmaydi.</p>
      </section>
    </div>
  )
}

export default MyStaysPage
