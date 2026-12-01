import { Link } from 'react-router-dom'
import { useQuery } from '@tanstack/react-query'
import { staysApi } from '../services/api'

// Bonus: eng ko'p tasdiqlangan turar joy qo'shgan foydalanuvchi va agentliklar
function TopContributors() {
  const { data } = useQuery({ queryKey: ['contributors'], queryFn: staysApi.contributors, staleTime: 1000 * 60 * 5 })
  if (!data) return null

  return (
    <section aria-labelledby="top-contributors" className="max-w-4xl mx-auto px-4 py-10">
      <div className="bg-white rounded-2xl shadow p-5 sm:p-6">
        <div className="flex flex-wrap items-baseline justify-between gap-2 mb-3">
          <h2 id="top-contributors" className="text-xl font-bold text-gray-900">🏆 Eng ko'p hissa qo'shganlar</h2>
          <Link to="/my-stays" className="text-sm text-primary-600 hover:underline">Turar joy qo'shish →</Link>
        </div>
        {data.top.length === 0 ? (
          <p className="text-gray-600">
            Hali hech kim yo'q. Internetda yo'q arzon hostel yoki mehmon uyini qo'shing va ro'yxatda birinchi bo'ling.
          </p>
        ) : (
          <ol className="divide-y divide-gray-100">
            {data.top.map((c, i) => (
              <li key={i} className="flex items-center justify-between gap-3 py-2">
                <span className="text-gray-900">
                  <span className="inline-block w-6 text-gray-500">{i + 1}.</span>
                  {c.is_agency ? '🏢' : '👤'} <span className="font-medium">{c.name}</span>
                  {c.badge && <span className="ml-2 text-xs text-amber-700">🏅 Mahalliy bilimdon</span>}
                </span>
                <span className="text-sm text-gray-600 flex-shrink-0">
                  {c.approved} ta joy · <span className="font-semibold text-amber-700">{c.points} ball</span>
                </span>
              </li>
            ))}
          </ol>
        )}
      </div>
    </section>
  )
}

export default TopContributors
