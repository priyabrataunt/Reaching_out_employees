import { NavLink, Route, Routes } from 'react-router-dom'
import Today from './pages/Today.jsx'
import Companies from './pages/Companies.jsx'
import CompanyDetail from './pages/CompanyDetail.jsx'
import Templates from './pages/Templates.jsx'

const tabs = [
  { to: '/', label: 'Today' },
  { to: '/companies', label: 'Companies' },
  { to: '/templates', label: 'Templates' },
]

export default function App() {
  return (
    <div className="min-h-screen bg-gray-50 text-gray-900">
      <nav className="border-b border-gray-200 bg-white px-4 py-3 flex items-center gap-4">
        <span className="font-bold text-lg">Runway</span>
        {tabs.map((t) => (
          <NavLink key={t.to} to={t.to} end={t.to === '/'}
            className={({ isActive }) =>
              `text-sm ${isActive ? 'font-semibold text-blue-700' : 'text-gray-600'}`}>
            {t.label}
          </NavLink>
        ))}
      </nav>
      <main className="mx-auto max-w-5xl p-4">
        <Routes>
          <Route path="/" element={<Today />} />
          <Route path="/companies" element={<Companies />} />
          <Route path="/companies/:id" element={<CompanyDetail />} />
          <Route path="/templates" element={<Templates />} />
        </Routes>
      </main>
    </div>
  )
}
