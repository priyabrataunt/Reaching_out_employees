import { useEffect, useMemo, useState } from 'react'
import { api } from '../api'

const AUDIENCES = ['', 'alumni', 'engineer', 'hiring_manager', 'recruiter', 'other']

const AUDIENCE_LABELS = {
  alumni: 'Alumni',
  engineer: 'Engineer',
  hiring_manager: 'Hiring manager',
  recruiter: 'Recruiter',
  other: 'Other / any contact',
}

function fill(body, values) {
  return body.replace(/\{([a-zA-Z_]+)\}/g, (m, key) =>
    values[key] ? values[key] : m)
}

function TemplateCard({ template }) {
  const [open, setOpen] = useState(false)
  const [values, setValues] = useState({})
  const [copied, setCopied] = useState(false)

  const vars = useMemo(
    () => (template.variables || '').split(',').map((v) => v.trim()).filter(Boolean),
    [template.variables],
  )
  const preview = fill(template.body, values)
  const missing = vars.filter((v) => !values[v])

  async function copy() {
    await navigator.clipboard.writeText(preview)
    setCopied(true)
    setTimeout(() => setCopied(false), 1500)
  }

  return (
    <div className="rounded-lg border border-gray-200 bg-white">
      <button onClick={() => setOpen(!open)}
        className="flex w-full items-center gap-2 p-3 text-left">
        <span className="font-medium">{template.name}</span>
        <span className="rounded-full bg-gray-100 px-2 py-0.5 text-xs text-gray-600">
          {AUDIENCE_LABELS[template.audience_type] || template.audience_type}
        </span>
        <span className="ml-auto text-xs text-gray-400">{open ? '▲' : '▼'}</span>
      </button>
      {!open && (
        <p className="px-3 pb-3 text-sm text-gray-500 line-clamp-2 whitespace-pre-line">
          {template.body}
        </p>
      )}
      {open && (
        <div className="border-t border-gray-100 p-3">
          {vars.length > 0 && (
            <div className="mb-3 grid grid-cols-2 gap-2 sm:grid-cols-3">
              {vars.map((v) => (
                <input key={v} value={values[v] || ''} placeholder={v}
                  onChange={(e) => setValues({ ...values, [v]: e.target.value })}
                  className="rounded border border-gray-300 px-2 py-1 text-sm" />
              ))}
            </div>
          )}
          <pre className="mb-3 whitespace-pre-wrap rounded bg-gray-50 p-3 font-sans text-sm">
            {preview}
          </pre>
          <div className="flex items-center gap-3">
            <button onClick={copy}
              className="rounded bg-blue-600 px-3 py-1.5 text-sm font-medium text-white hover:bg-blue-700">
              {copied ? 'Copied!' : 'Copy message'}
            </button>
            {missing.length > 0 && (
              <span className="text-xs text-amber-600">
                unfilled: {missing.join(', ')}
              </span>
            )}
            <span className="ml-auto text-xs text-gray-400">
              {preview.trim().split(/\s+/).length} words
            </span>
          </div>
        </div>
      )}
    </div>
  )
}

export default function Templates() {
  const [templates, setTemplates] = useState([])
  const [audience, setAudience] = useState('')

  useEffect(() => { api.get('/templates').then(setTemplates) }, [])

  const shown = audience
    ? templates.filter((t) => t.audience_type === audience)
    : templates

  return (
    <div>
      <div className="mb-3 flex flex-wrap items-center gap-2">
        {AUDIENCES.map((a) => (
          <button key={a} onClick={() => setAudience(a)}
            className={`rounded-full border border-gray-300 px-3 py-1 text-sm ${audience === a ? 'bg-blue-600 text-white' : 'bg-white'}`}>
            {a ? AUDIENCE_LABELS[a] : 'All'}
          </button>
        ))}
      </div>
      <p className="mb-3 text-xs text-gray-500">
        Fill the variables, tweak the preview wording to fit, then copy and paste into
        LinkedIn or email — the app never sends anything. Rules: under ~120 words, one
        clear ask, always a live project link.
      </p>
      <div className="space-y-2">
        {shown.map((t) => <TemplateCard key={t.id} template={t} />)}
      </div>
    </div>
  )
}
