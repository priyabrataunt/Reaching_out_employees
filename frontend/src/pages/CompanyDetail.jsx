import { useCallback, useEffect, useState } from 'react'
import { useParams } from 'react-router-dom'
import { api, ApiError } from '../api'
import Badge from '../components/Badge.jsx'
import { fmtDate } from '../lib/format'

export default function CompanyDetail() {
  const { id } = useParams()
  const [data, setData] = useState(null)
  const [tab, setTab] = useState('contacts')
  const load = useCallback(() => api.get(`/companies/${id}`).then(setData), [id])
  useEffect(() => { load() }, [load])

  if (!data) return <p className="text-gray-400">Loading…</p>
  const { company, roles, contacts, warnings } = data

  return (
    <div>
      <div className="mb-1 flex items-center gap-2">
        <h1 className="text-xl font-bold">{company.name}</h1>
        <Badge kind={company.tier} />
        <Badge kind={company.sponsorship_status} />
        <span className="text-sm text-gray-500">{company.status}</span>
      </div>
      {warnings.map((w) => (
        <p key={w} className="mb-1 rounded bg-amber-50 px-2 py-1 text-sm text-amber-800">⚠ {w}</p>
      ))}
      {company.notes && <p className="mb-3 text-sm text-gray-600">{company.notes}</p>}

      <div className="mb-3 flex gap-2">
        {['contacts', 'roles'].map((t) => (
          <button key={t} onClick={() => setTab(t)}
            className={`rounded px-3 py-1 text-sm ${tab === t ? 'bg-blue-600 text-white' : 'border border-gray-300 bg-white'}`}>
            {t} ({t === 'contacts' ? contacts.length : roles.length})
          </button>
        ))}
      </div>

      {tab === 'contacts'
        ? <Contacts companyId={id} contacts={contacts} reload={load} />
        : <Roles roles={roles} reload={load} />}
    </div>
  )
}

function Contacts({ companyId, contacts, reload }) {
  const [name, setName] = useState('')
  const [type, setType] = useState('alumni')

  const add = async (e) => {
    e.preventDefault()
    const r = await api.post(`/companies/${companyId}/contacts`, { name, type })
    if (r.warnings.length) alert(r.warnings.join('\n'))
    setName(''); reload()
  }

  const logOutreach = async (contact, force = false) => {
    const body = { contact_id: contact.id, channel: 'linkedin', body_snapshot: '' }
    try {
      await api.post(`/threads?force=${force}`, body)
      alert(`Thread started with ${contact.name} — follow-up timer running.`)
      reload()
    } catch (e) {
      if (e instanceof ApiError && e.status === 409 && !force) {
        const prior = e.detail.prior_thread
        if (confirm(`${e.detail.message}\n\nPrior thread sent ${fmtDate(prior.sent_at)} (status: ${prior.status}).\n\nSend anyway?`)) {
          logOutreach(contact, true)
        }
      } else { alert(e.message) }
    }
  }

  return (
    <div>
      <form onSubmit={add} className="mb-3 flex gap-2">
        <input required value={name} onChange={(e) => setName(e.target.value)}
          placeholder="Name" className="rounded border border-gray-300 px-2 py-1 text-sm" />
        <select value={type} onChange={(e) => setType(e.target.value)}
          className="rounded border border-gray-300 px-2 py-1 text-sm">
          {['alumni', 'engineer', 'hiring_manager', 'recruiter', 'other'].map((t) =>
            <option key={t}>{t}</option>)}
        </select>
        <button className="rounded bg-blue-600 px-3 py-1 text-sm text-white">Add contact</button>
      </form>
      <ul className="space-y-2">
        {contacts.map((c) => (
          <li key={c.id} className="flex items-center justify-between rounded-lg border border-gray-200 bg-white p-3 text-sm">
            <span><b>{c.name}</b> · {c.type}{c.same_school ? ' · 🎓 same school' : ''} · {c.status}</span>
            <button onClick={() => logOutreach(c)}
              className="rounded bg-blue-600 px-2 py-1 text-xs text-white">Log outreach</button>
          </li>
        ))}
      </ul>
    </div>
  )
}

function Roles({ roles, reload }) {
  const setStatus = async (role, status) => {
    await api.patch(`/roles/${role.id}`, { status })
    reload()
  }
  return (
    <ul className="space-y-2">
      {roles.map((r) => (
        <li key={r.id} className="flex items-center justify-between rounded-lg border border-gray-200 bg-white p-3 text-sm">
          <span>
            {r.fresh && <Badge kind="verified" label="apply now" />} <b>{r.title}</b>
            {r.date_posted && <span className="text-gray-500"> · posted {fmtDate(r.date_posted)}</span>}
          </span>
          <select value={r.status} onChange={(e) => setStatus(r, e.target.value)}
            className="rounded border border-gray-300 px-2 py-1 text-xs">
            {['open_not_applied', 'applied', 'oa', 'screen', 'onsite', 'offer', 'rejected', 'closed']
              .map((s) => <option key={s}>{s}</option>)}
          </select>
        </li>
      ))}
    </ul>
  )
}
