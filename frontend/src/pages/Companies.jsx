import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { api } from '../api'
import Badge from '../components/Badge.jsx'

const TIERS = ['', 'T1', 'T2', 'bench']

export default function Companies() {
  const [rows, setRows] = useState([])
  const [tier, setTier] = useState('')
  const [q, setQ] = useState('')

  useEffect(() => {
    const params = new URLSearchParams()
    if (tier) params.set('tier', tier)
    if (q) params.set('q', q)
    api.get(`/companies?${params}`).then(setRows)
  }, [tier, q])

  return (
    <div>
      <div className="mb-3 flex items-center gap-2">
        {TIERS.map((t) => (
          <button key={t} onClick={() => setTier(t)}
            className={`rounded-full border border-gray-300 px-3 py-1 text-sm ${tier === t ? 'bg-blue-600 text-white' : 'bg-white'}`}>
            {t || 'All'}
          </button>
        ))}
        <input value={q} onChange={(e) => setQ(e.target.value)} placeholder="Search…"
          className="ml-auto rounded border border-gray-300 px-2 py-1 text-sm" />
      </div>
      <div className="overflow-x-auto rounded-lg border border-gray-200 bg-white">
        <table className="w-full text-sm">
          <thead className="bg-gray-50 text-left text-xs uppercase text-gray-500">
            <tr><th className="p-2">Company</th><th className="p-2">Tier</th>
                <th className="p-2">Status</th><th className="p-2">Sponsorship</th>
                <th className="p-2">Size</th></tr>
          </thead>
          <tbody>
            {rows.map((c) => (
              <tr key={c.id} className="border-t border-gray-100 hover:bg-gray-50">
                <td className="p-2"><Link className="font-medium text-blue-700" to={`/companies/${c.id}`}>{c.name}</Link></td>
                <td className="p-2"><Badge kind={c.tier} /></td>
                <td className="p-2">{c.status}</td>
                <td className="p-2"><Badge kind={c.sponsorship_status} /></td>
                <td className="p-2 text-gray-500">{c.size_band || '—'}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  )
}
