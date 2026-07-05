const COLORS = {
  verified: 'bg-green-100 text-green-800',
  likely: 'bg-lime-100 text-lime-800',
  unverified: 'bg-amber-100 text-amber-800',
  does_not_sponsor: 'bg-red-100 text-red-800',
  cap_exempt: 'bg-sky-100 text-sky-800',
  T1: 'bg-purple-100 text-purple-800',
  T2: 'bg-blue-100 text-blue-800',
  bench: 'bg-gray-100 text-gray-600',
  default: 'bg-gray-100 text-gray-700',
}

export default function Badge({ kind, label }) {
  return (
    <span className={`inline-block rounded-full px-2 py-0.5 text-xs font-medium ${COLORS[kind] || COLORS.default}`}>
      {label ?? kind}
    </span>
  )
}
