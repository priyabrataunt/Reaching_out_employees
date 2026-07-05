import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { api } from '../api'
import Badge from '../components/Badge.jsx'
import { dueLabel } from '../lib/format'

function Section({ title, count, children }) {
  return (
    <section className="mb-6">
      <h2 className="mb-2 font-semibold">{title} <span className="text-gray-400">({count})</span></h2>
      {count === 0 ? <p className="text-sm text-gray-400">Nothing here 🎉</p> : children}
    </section>
  )
}

export default function Today() {
  const [data, setData] = useState(null)
  const [err, setErr] = useState(null)
  const load = () => api.get('/today').then(setData).catch((e) => setErr(e.message))
  useEffect(() => { load() }, [])

  if (err) return <p className="text-red-600">Backend unreachable: {err}</p>
  if (!data) return <p className="text-gray-400">Loading…</p>
  const { followups_due, fresh_postings, weekly, rechecks_due, rejection_replies, funnel } = data

  const followup = async (id) => { await api.post(`/threads/${id}/followup`); load() }
  const reply = async (id) => { await api.post(`/threads/${id}/reply`, { outcome: null }); load() }

  return (
    <div>
      <div className="mb-6 grid grid-cols-2 gap-3 sm:grid-cols-5">
        {[['Sends', funnel.sends], ['Replies', funnel.replies],
          ['Referrals', funnel.referrals], ['Interviews', funnel.interviews],
          ['Reply rate', `${funnel.reply_rate}%`]].map(([k, v]) => (
          <div key={k} className="rounded-lg border border-gray-200 bg-white p-3 text-center">
            <div className="text-xl font-bold">{v}</div>
            <div className="text-xs text-gray-500">{k} · 4wk</div>
          </div>
        ))}
      </div>

      <div className="mb-6 rounded-lg border border-gray-200 bg-white p-3 text-sm">
        ③ Weekly outreach: <b>{weekly.sent}</b> / goal {weekly.goal}
        {weekly.warning && <span className="ml-2 text-amber-700">⚠ {weekly.warning}</span>}
      </div>

      <Section title="① Follow-ups due" count={followups_due.length}>
        <ul className="space-y-2">
          {followups_due.map((t) => (
            <li key={t.id} className="flex items-center justify-between rounded-lg border border-gray-200 bg-white p-3 text-sm">
              <span><b>{t.contact_name}</b> · {t.company_name} · <span className="text-amber-700">{dueLabel(t.followup_due)}</span></span>
              <span className="flex gap-2">
                <button onClick={() => followup(t.id)} className="rounded bg-blue-600 px-2 py-1 text-xs text-white">Log follow-up</button>
                <button onClick={() => reply(t.id)} className="rounded border border-gray-300 px-2 py-1 text-xs">Got reply</button>
              </span>
            </li>
          ))}
        </ul>
      </Section>

      <Section title="② Fresh postings (≤48h — apply now)" count={fresh_postings.length}>
        <ul className="space-y-2">
          {fresh_postings.map((r) => (
            <li key={r.id} className="rounded-lg border border-gray-200 bg-white p-3 text-sm">
              <Link className="text-blue-700 underline" to={`/companies/${r.company_id}`}>{r.company_name}</Link>
              {' — '}{r.title}{' '}
              {r.url && <a href={r.url} target="_blank" rel="noreferrer" className="text-xs text-gray-500 underline">posting ↗</a>}
            </li>
          ))}
        </ul>
      </Section>

      <TaskList title="④ Bench rechecks due" items={rechecks_due} onDone={load} />
      <TaskList title="⑤ Rejection replies pending (template B5)" items={rejection_replies} onDone={load} />
    </div>
  )
}

function TaskList({ title, items, onDone }) {
  const done = async (id) => { await api.patch(`/tasks/${id}`, { done: true }); onDone() }
  return (
    <Section title={title} count={items.length}>
      <ul className="space-y-2">
        {items.map((t) => (
          <li key={t.id} className="flex items-center justify-between rounded-lg border border-gray-200 bg-white p-3 text-sm">
            <span>{t.note || t.type} <Badge kind="default" label={t.due_date} /></span>
            <button onClick={() => done(t.id)} className="rounded border border-gray-300 px-2 py-1 text-xs">Done</button>
          </li>
        ))}
      </ul>
    </Section>
  )
}
