import { useCallback, useEffect, useRef, useState } from 'react'
import axios from 'axios'
import './App.css'

const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000/api/v1'

const api = axios.create({ baseURL: API_URL })

function Icon({ name, size = 20 }) {
  const paths = {
    grid: <><rect x="3" y="3" width="7" height="7" rx="2"/><rect x="14" y="3" width="7" height="7" rx="2"/><rect x="3" y="14" width="7" height="7" rx="2"/><rect x="14" y="14" width="7" height="7" rx="2"/></>,
    file: <><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><path d="M14 2v6h6M8 13h8M8 17h6"/></>,
    search: <><circle cx="11" cy="11" r="7"/><path d="m20 20-4-4"/></>,
    user: <><circle cx="12" cy="8" r="4"/><path d="M4 21a8 8 0 0 1 16 0"/></>,
    bell: <><path d="M18 8a6 6 0 0 0-12 0c0 7-3 7-3 9h18c0-2-3-2-3-9M10 21h4"/></>,
    plus: <><path d="M12 5v14M5 12h14"/></>,
    arrow: <><path d="M5 12h14M13 6l6 6-6 6"/></>,
    pin: <><path d="M20 10c0 5-8 12-8 12S4 15 4 10a8 8 0 1 1 16 0z"/><circle cx="12" cy="10" r="2"/></>,
    spark: <><path d="m12 3 1.9 5.8L20 11l-6.1 2.2L12 19l-1.9-5.8L4 11l6.1-2.2L12 3z"/><path d="m19 14 1 2.5 2.5 1-2.5 1L19 21l-1-2.5-2.5-1 2.5-1L19 14z"/></>,
    chart: <><path d="M4 20V10M10 20V4M16 20v-7M22 20H2"/></>,
  }
  return <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">{paths[name]}</svg>
}

const statusLabels = {
  pending: 'Pending',
  under_review: 'Under review',
  in_progress: 'In progress',
  resolved: 'Resolved',
  rejected: 'Rejected',
  closed: 'Closed',
}

const applicationStatusLabels = {
  DRAFT: 'Draft',
  SUBMITTED: 'Submitted to CivicAI',
  UNDER_REVIEW: 'Under review',
  ADDITIONAL_INFORMATION_REQUIRED: 'Additional information required',
  APPROVED: 'Approved',
  REJECTED: 'Rejected',
}

const applicationEventLabels = {
  created: 'Draft created',
  submitted: 'Submitted to CivicAI',
  assigned: 'Officer assignment updated',
  status_updated: 'Status updated',
  additional_information_requested: 'Additional information requested',
  additional_information_received: 'Additional information received',
}

function App() {
  const [token, setToken] = useState(() => localStorage.getItem('civicai_token'))
  const [user, setUser] = useState(() => {
    const saved = localStorage.getItem('civicai_user')
    return saved ? JSON.parse(saved) : null
  })
  const [activeView, setActiveView] = useState('dashboard')
  const [authMode, setAuthMode] = useState(null)
  const [toast, setToast] = useState('')

  useEffect(() => {
    api.defaults.headers.common.Authorization = token ? `Bearer ${token}` : undefined
  }, [token])

  useEffect(() => {
    if (!toast) return
    const timer = setTimeout(() => setToast(''), 3500)
    return () => clearTimeout(timer)
  }, [toast])

  function login(data) {
    setToken(data.access_token)
    setUser(data.user)
    localStorage.setItem('civicai_token', data.access_token)
    localStorage.setItem('civicai_user', JSON.stringify(data.user))
    setAuthMode(null)
    setToast(`Welcome back, ${data.user.name}`)
  }

  function logout() {
    setToken(null)
    setUser(null)
    localStorage.removeItem('civicai_token')
    localStorage.removeItem('civicai_user')
    setActiveView('dashboard')
  }

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <button className="brand" onClick={() => setActiveView('dashboard')} aria-label="CivicAI home">
          <span className="brand-mark"><span>C</span></span>
          <span>Civic<span>AI</span></span>
        </button>
        <nav className="nav-list" aria-label="Main navigation">
          <NavButton icon="grid" label="Overview" active={activeView === 'dashboard'} onClick={() => setActiveView('dashboard')} />
          <NavButton icon="file" label="My complaints" active={activeView === 'complaints'} onClick={() => setActiveView('complaints')} />
          <NavButton icon="search" label="Schemes" active={activeView === 'schemes'} onClick={() => setActiveView('schemes')} />
          <NavButton icon="grid" label="Services" active={activeView === 'services'} onClick={() => setActiveView('services')} />
          {token && user && <NavButton icon="file" label={user.role === 'officer' ? 'Scheme reviews' : user.role === 'admin' ? 'Scheme monitor' : 'My applications'} active={activeView === 'applications'} onClick={() => setActiveView('applications')} />}
          <NavButton icon="spark" label="AI insights" active={activeView === 'intelligence'} onClick={() => setActiveView('intelligence')} />
          <NavButton icon="spark" label="Assistant" active={activeView === 'assistant'} onClick={() => setActiveView('assistant')} />
          {user && ['officer', 'admin'].includes(user.role) && <NavButton icon="chart" label="Analytics" active={activeView === 'analytics'} onClick={() => setActiveView('analytics')} />}
          {token && <NavButton icon="bell" label="Notifications" active={activeView === 'notifications'} onClick={() => setActiveView('notifications')} />}
        </nav>
        <div className="sidebar-help">
          <span className="help-icon">?</span>
          <div><strong>Need help?</strong><small>Citizen support</small></div>
          <button aria-label="Open help">→</button>
        </div>
      </aside>

      <main className="main-area">
        <header className="topbar">
          <div>
            <p className="eyebrow">Citizen services portal</p>
            <h1>{activeView === 'dashboard' ? 'Good morning' : activeView === 'complaints' ? 'Complaints' : activeView === 'schemes' ? 'Government schemes' : activeView === 'services' ? 'Government services' : activeView === 'applications' ? user?.role === 'officer' ? 'Scheme application reviews' : user?.role === 'admin' ? 'Scheme application monitoring' : 'My scheme applications' : activeView === 'assistant' ? 'Citizen assistant' : activeView === 'analytics' ? 'Administrative Analytics' : activeView === 'notifications' ? 'Notifications' : 'AI Complaint Intelligence'}</h1>
          </div>
          <div className="topbar-actions">
            <button className="icon-button" aria-label="Notifications" onClick={() => token ? setActiveView('notifications') : setAuthMode('login')}><Icon name="bell" /></button>
            {user ? (
              <div className="profile">
                <div className="avatar">{user.name.split(' ').map(part => part[0]).join('').slice(0, 2)}</div>
                <div><strong>{user.name}</strong><small>{user.role}</small></div>
                <button onClick={logout} className="logout-button">Log out</button>
              </div>
            ) : (
              <button className="primary-button" onClick={() => setAuthMode('login')}>Sign in</button>
            )}
          </div>
        </header>

        {activeView === 'dashboard' && <Dashboard user={user} setView={setActiveView} setAuthMode={setAuthMode} />}
        {activeView === 'complaints' && <Complaints token={token} setAuthMode={setAuthMode} toast={setToast} />}
        {activeView === 'schemes' && <Schemes token={token} setAuthMode={setAuthMode} setView={setActiveView} toast={setToast} />}
        {activeView === 'services' && <ServiceDirectory token={token} user={user} setAuthMode={setAuthMode} toast={setToast} />}
        {activeView === 'applications' && <SchemeApplications token={token} user={user} setAuthMode={setAuthMode} toast={setToast} />}
        {activeView === 'intelligence' && <ComplaintIntelligence token={token} setAuthMode={setAuthMode} />}
        {activeView === 'assistant' && <CitizenAssistant token={token} setAuthMode={setAuthMode} />}
        {activeView === 'analytics' && <AnalyticsDashboard token={token} setAuthMode={setAuthMode} />}
        {activeView === 'notifications' && <NotificationsView token={token} setAuthMode={setAuthMode} />}
      </main>

      {authMode && <AuthModal mode={authMode} setMode={setAuthMode} onClose={() => setAuthMode(null)} onLogin={login} toast={setToast} />}
      {toast && <div className="toast">{toast}</div>}
    </div>
  )
}

function NavButton({ icon, label, active, onClick }) {
  return <button className={active ? 'nav-item active' : 'nav-item'} onClick={onClick}><Icon name={icon} /><span>{label}</span></button>
}

function Dashboard({ user, setView, setAuthMode }) {
  return (
    <div className="content dashboard">
      <section className="welcome-card">
        <div>
          <span className="card-kicker">CivicAI services</span>
          <h2>How can we help you today?</h2>
          <p>Report a civic issue or discover a government scheme that can support you.</p>
          <div className="welcome-actions">
            <button className="primary-button" onClick={() => user ? setView('complaints') : setAuthMode('login')}>
              <Icon name="plus" size={18} /> Report a complaint
            </button>
            <button className="secondary-button" onClick={() => setView('schemes')}>Explore schemes <Icon name="arrow" size={17} /></button>
          </div>
        </div>
        <div className="city-illustration" aria-hidden="true">
          <div className="sun"></div><div className="cloud cloud-one"></div><div className="cloud cloud-two"></div>
          <div className="building building-one"><i></i><i></i><i></i></div>
          <div className="building building-two"><i></i><i></i></div>
          <div className="tree tree-one"></div><div className="tree tree-two"></div>
        </div>
      </section>

      <section>
        <div className="section-heading"><div><span className="card-kicker">Quick actions</span><h2>What would you like to do?</h2></div></div>
        <div className="action-grid">
          <ActionCard icon="file" title="Register a complaint" text="Report roads, sanitation, water, or other civic issues." onClick={() => user ? setView('complaints') : setAuthMode('login')} />
          <ActionCard icon="search" title="Find schemes" text="Search verified public schemes and eligibility criteria." onClick={() => setView('schemes')} />
          {user?.role === 'citizen' && <ActionCard icon="file" title="Track scheme applications" text="View your CivicAI application references, review status, and requests for information." onClick={() => setView('applications')} />}
          <ActionCard icon="grid" title="Government services" text="Find service requirements, departments, and application instructions." onClick={() => user ? setView('services') : setAuthMode('login')} />
          <ActionCard icon="pin" title="Track progress" text="Track a complaint using its unique tracking number." onClick={() => setView('complaints')} />
          <ActionCard icon="spark" title="AI complaint intelligence" text="Try classification with a fictional, non-sensitive example." onClick={() => setView('intelligence')} />
          {user && ['officer', 'admin'].includes(user.role) && <ActionCard icon="chart" title="Administrative analytics" text="Review anonymized complaint trends and department performance." onClick={() => setView('analytics')} />}
        </div>
      </section>
    </div>
  )
}

function ActionCard({ icon, title, text, onClick }) {
  return (
    <button className="action-card" onClick={onClick}>
      <span className="action-icon"><Icon name={icon} size={22} /></span>
      <div><h3>{title}</h3><p>{text}</p></div>
      <span className="card-arrow"><Icon name="arrow" size={17} /></span>
    </button>
  )
}

function AuthModal({ mode, setMode, onClose, onLogin, toast }) {
  const [form, setForm] = useState({ name: '', email: '', password: '' })
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  function update(event) {
    setForm({ ...form, [event.target.name]: event.target.value })
  }

  async function submit(event) {
    event.preventDefault()
    setLoading(true)
    setError('')
    try {
      if (mode === 'register') {
        await api.post('/auth/register', { name: form.name, email: form.email, password: form.password })
        toast('Account created. Please sign in.')
        setMode('login')
        setForm({ ...form, password: '' })
      } else {
        const response = await api.post('/auth/login', { email: form.email, password: form.password })
        onLogin(response.data)
      }
    } catch (err) {
      const detail = err.response?.data?.detail
      setError(typeof detail === 'string' ? detail : 'Please check your details and try again.')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="modal-backdrop" onMouseDown={(event) => event.target === event.currentTarget && onClose()}>
      <form className="auth-modal" onSubmit={submit}>
        <button type="button" className="modal-close" onClick={onClose}>×</button>
        <div className="auth-logo"><span>C</span></div>
        <h2>{mode === 'register' ? 'Create your account' : 'Welcome back'}</h2>
        <p>{mode === 'register' ? 'Join CivicAI to report and track civic issues.' : 'Sign in to access your citizen services.'}</p>
        {mode === 'register' && <label>Full name<input name="name" value={form.name} onChange={update} minLength="2" required /></label>}
        <label>Email address<input name="email" type="email" value={form.email} onChange={update} required /></label>
        <label>Password<input name="password" type="password" value={form.password} onChange={update} minLength={mode === 'register' ? 8 : 1} required /></label>
        {error && <div className="form-error">{error}</div>}
        <button className="primary-button auth-submit" disabled={loading}>{loading ? 'Please wait…' : mode === 'register' ? 'Create account' : 'Sign in'}</button>
        <button type="button" className="text-button" onClick={() => setMode(mode === 'login' ? 'register' : 'login')}>
          {mode === 'login' ? 'New to CivicAI? Create an account' : 'Already have an account? Sign in'}
        </button>
      </form>
    </div>
  )
}

function Complaints({ token, setAuthMode, toast }) {
  const [complaints, setComplaints] = useState([])
  const [loading, setLoading] = useState(false)
  const [showForm, setShowForm] = useState(false)
  const [form, setForm] = useState({ title: '', description: '' })
  const [tracking, setTracking] = useState('')

  const loadComplaints = useCallback(async () => {
    setLoading(true)
    try {
      const response = await api.get('/complaints/')
      setComplaints(response.data)
    } catch {
      toast('Unable to load complaints.')
    } finally {
      setLoading(false)
    }
  }, [toast])

  useEffect(() => {
    if (token) {
      const timer = setTimeout(() => loadComplaints(), 0)
      return () => clearTimeout(timer)
    }
  }, [token, loadComplaints])

  async function submit(event) {
    event.preventDefault()
    try {
      await api.post('/complaints/', form)
      setForm({ title: '', description: '' })
      setShowForm(false)
      toast('Complaint submitted successfully.')
      await loadComplaints()
    } catch (err) {
      toast(err.response?.data?.detail?.[0]?.msg || 'Could not submit complaint.')
    }
  }

  async function trackComplaint(event) {
    event.preventDefault()
    if (!tracking.trim()) return
    try {
      const response = await api.get(`/complaints/track/${encodeURIComponent(tracking.trim())}`)
      setComplaints([response.data])
      toast(`Found complaint ${response.data.tracking_number}`)
    } catch {
      toast('No complaint found with that tracking number.')
    }
  }

  async function updateStatus(id, status, remark = null, resolutionNote = null) {
    try {
      await api.patch(`/complaints/${id}/status`, {
        status,
        ...(remark ? { remark } : {}),
        ...(resolutionNote ? { resolution_note: resolutionNote } : {}),
      })
      toast('Complaint status updated.')
      await loadComplaints()
    } catch (err) {
      toast(err.response?.data?.detail || 'Could not update status.')
    }
  }

  if (!token) {
    return <div className="content empty-state"><span className="empty-icon"><Icon name="file" size={28} /></span><h2>Sign in to manage complaints</h2><p>Submit, view, and track civic issues securely.</p><button className="primary-button" onClick={() => setAuthMode('login')}>Sign in</button></div>
  }

  return (
    <div className="content">
      <div className="complaint-toolbar">
        <form className="search-track" onSubmit={trackComplaint}>
          <Icon name="search" size={18} />
          <input value={tracking} onChange={event => setTracking(event.target.value)} placeholder="Track by complaint number" />
          <button type="submit">Track</button>
        </form>
        <button className="primary-button" onClick={() => setShowForm(!showForm)}><Icon name="plus" size={18} /> New complaint</button>
      </div>

      {showForm && (
        <form className="complaint-form" onSubmit={submit}>
          <div className="form-heading"><div><span className="card-kicker">New report</span><h2>Describe the civic issue</h2></div><button type="button" className="modal-close static" onClick={() => setShowForm(false)}>×</button></div>
          <label>Title<input value={form.title} onChange={event => setForm({ ...form, title: event.target.value })} minLength="5" maxLength="200" placeholder="e.g. Water leakage near market road" required /></label>
          <label>Description<textarea value={form.description} onChange={event => setForm({ ...form, description: event.target.value })} minLength="10" maxLength="10000" placeholder="Describe the location, issue, and urgency…" required /></label>
          <div className="form-actions"><button type="button" className="secondary-button" onClick={() => setShowForm(false)}>Cancel</button><button className="primary-button">Submit complaint</button></div>
        </form>
      )}

      <section className="complaints-section">
        <div className="section-heading"><div><span className="card-kicker">Recent activity</span><h2>Your complaints</h2></div><button className="text-button" onClick={loadComplaints}>Refresh</button></div>
        {loading ? <div className="loading">Loading complaints…</div> : complaints.length === 0 ? <div className="empty-inline"><Icon name="file" size={24} /><p>No complaints found.</p></div> :
          <div className="complaint-list">{complaints.map(item => <ComplaintCard key={item.id} item={item} onStatusChange={updateStatus} />)}</div>}
      </section>
    </div>
  )
}

function AnalyticsDashboard({ token, setAuthMode }) {
  const [analytics, setAnalytics] = useState(null)
  const [filters, setFilters] = useState({ status: '', category: '', priority: '', granularity: 'daily' })
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  const loadAnalytics = useCallback(async () => {
    setLoading(true)
    setError('')
    try {
      const params = {}
      if (filters.status) params.status = filters.status
      if (filters.category) params.category = filters.category
      if (filters.priority) params.priority = filters.priority
      params.granularity = filters.granularity
      const response = await api.get('/analytics/overview', { params })
      setAnalytics(response.data)
    } catch (requestError) {
      const detail = requestError.response?.data?.detail
      setError(typeof detail === 'string' ? detail : 'Unable to load analytics.')
    } finally {
      setLoading(false)
    }
  }, [filters])

  useEffect(() => {
    if (token) {
      const timer = setTimeout(() => loadAnalytics(), 0)
      return () => clearTimeout(timer)
    }
  }, [token, loadAnalytics])

  function updateFilter(event) {
    setFilters(current => ({ ...current, [event.target.name]: event.target.value }))
  }

  if (!token) {
    return <div className="content empty-state"><span className="empty-icon"><Icon name="chart" size={28} /></span><h2>Authorization required</h2><p>Sign in with an officer or administrator account.</p><button className="primary-button" onClick={() => setAuthMode('login')}>Sign in</button></div>
  }

  const maxDepartment = analytics ? Math.max(1, ...analytics.departments.map(item => item.count)) : 1
  const maxCategory = analytics ? Math.max(1, ...analytics.categories.map(item => item.count)) : 1
  const maxTrend = analytics ? Math.max(1, ...analytics.trends.map(item => item.count)) : 1

  return (
    <div className="content analytics-content">
      <section className="analytics-toolbar">
        <div>
          <span className="card-kicker">Anonymized operations</span>
          <h2>Complaint overview</h2>
        </div>
        <button className="secondary-button" onClick={loadAnalytics} disabled={loading}>{loading ? 'Refreshing…' : 'Refresh'}</button>
      </section>

      <form className="analytics-filters" onSubmit={event => { event.preventDefault(); loadAnalytics() }}>
        <label>Status<select name="status" value={filters.status} onChange={updateFilter}><option value="">All statuses</option>{Object.keys(statusLabels).map(status => <option key={status} value={status}>{statusLabels[status]}</option>)}</select></label>
        <label>Category<select name="category" value={filters.category} onChange={updateFilter}><option value="">All categories</option>{['water_supply','sanitation','roads','electricity','public_safety','healthcare','education','other'].map(category => <option key={category} value={category}>{category.replaceAll('_',' ')}</option>)}</select></label>
        <label>Priority<select name="priority" value={filters.priority} onChange={updateFilter}><option value="">All priorities</option><option value="low">Low</option><option value="medium">Medium</option><option value="high">High</option><option value="urgent">Urgent</option></select></label>
        <label>Trend<select name="granularity" value={filters.granularity} onChange={updateFilter}><option value="daily">Daily</option><option value="monthly">Monthly</option></select></label>
      </form>

      {error && <div className="classification-error" role="alert">{error}</div>}
      {analytics && (
        <>
          <section className="analytics-summary">
            <MetricCard label="Total complaints" value={analytics.summary.total} />
            <MetricCard label="Pending" value={analytics.summary.pending} />
            <MetricCard label="In progress" value={analytics.summary.in_progress} />
            <MetricCard label="Resolved" value={analytics.summary.resolved} />
            <MetricCard label="Resolution rate" value={`${analytics.summary.resolution_rate}%`} accent />
          </section>

          <section className="analytics-insights">
            <div className="section-heading"><div><span className="card-kicker">Administrative intelligence</span><h2>Key insights</h2></div></div>
            <div className="insight-grid">{analytics.insights.map((insight, index) => <article className="insight-card" key={insight}><span>{String(index + 1).padStart(2, '0')}</span><p>{insight}</p></article>)}</div>
          </section>

          <section className="analytics-grid">
            <ChartCard title="Department distribution" items={analytics.departments} max={maxDepartment} />
            <ChartCard title="Category distribution" items={analytics.categories} max={maxCategory} />
          </section>

          <section className="analytics-grid">
            <ChartCard title="Priority distribution" items={analytics.priorities} max={Math.max(1, ...analytics.priorities.map(item => item.count))} />
            <ChartCard title="Status breakdown" items={analytics.status_breakdown} max={Math.max(1, ...analytics.status_breakdown.map(item => item.count))} />
          </section>

          <section className="trend-card">
            <div className="section-heading"><div><span className="card-kicker">{filters.granularity} trend</span><h2>Complaint volume</h2></div></div>
            {analytics.trends.length === 0 ? <div className="empty-inline"><p>No matching trends.</p></div> : (
              <div className="trend-bars">{analytics.trends.map(item => <div className="trend-column" key={item.period}><div className="trend-value">{item.count}</div><div className="trend-bar" style={{ height: `${Math.max(8, (item.count / maxTrend) * 150)}px` }}></div><span>{item.period}</span></div>)}</div>
            )}
          </section>
        </>
      )}
    </div>
  )
}

function MetricCard({ label, value, accent = false }) {
  return <article className={accent ? 'metric-card accent' : 'metric-card'}><span>{label}</span><strong>{value}</strong></article>
}

function ChartCard({ title, items, max }) {
  return (
    <article className="chart-card">
      <h3>{title}</h3>
      {items.length === 0 ? <p className="chart-empty">No matching records.</p> : <div className="bar-list">{items.map(item => <div className="bar-row" key={item.name}><div><span>{item.name}</span><strong>{item.count}</strong></div><div className="bar-track"><div className="bar-fill" style={{ width: `${(item.count / max) * 100}%` }}></div></div></div>)}</div>}
    </article>
  )
}

function NotificationsView({ token, setAuthMode }) {
  const [notifications, setNotifications] = useState([])
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  const loadNotifications = useCallback(async () => {
    setLoading(true)
    setError('')
    try {
      const response = await api.get('/notifications/')
      setNotifications(response.data)
    } catch {
      setError('Unable to load notification history.')
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    if (token) {
      const timer = setTimeout(() => loadNotifications(), 0)
      return () => clearTimeout(timer)
    }
  }, [token, loadNotifications])

  async function markRead(notification) {
    if (notification.is_read) return
    try {
      await api.patch(`/notifications/${notification.id}/read`)
      setNotifications(current => current.map(item => item.id === notification.id ? { ...item, is_read: true } : item))
    } catch {
      setError('Unable to mark notification as read.')
    }
  }

  if (!token) {
    return <div className="content empty-state"><span className="empty-icon"><Icon name="bell" size={28} /></span><h2>Sign in to view notifications</h2><button className="primary-button" onClick={() => setAuthMode('login')}>Sign in</button></div>
  }

  return (
    <div className="content notifications-content">
      <div className="section-heading"><div><span className="card-kicker">Citizen updates</span><h2>Notification history</h2></div><button className="text-button" onClick={loadNotifications}>Refresh</button></div>
      {error && <div className="classification-error" role="alert">{error}</div>}
      {loading ? <div className="loading">Loading notifications…</div> : notifications.length === 0 ? <div className="empty-inline"><Icon name="bell" size={24} /><p>No notifications yet.</p></div> :
        <div className="notification-list">{notifications.map(notification => (
          <button className={notification.is_read ? 'notification-card read' : 'notification-card'} key={notification.id} onClick={() => markRead(notification)}>
            <span className="notification-dot"></span>
            <div><strong>{notification.title}</strong><p>{notification.message}</p><small>{new Date(notification.created_at).toLocaleString()}</small></div>
            <span className="notification-state">{notification.is_read ? 'Read' : 'Mark read'}</span>
          </button>
        ))}</div>}
    </div>
  )
}

function ComplaintIntelligence({ token, setAuthMode }) {
  const [complaintText, setComplaintText] = useState('')
  const [confirmedSynthetic, setConfirmedSynthetic] = useState(false)
  const [result, setResult] = useState(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  async function classify(event) {
    event.preventDefault()
    setLoading(true)
    setError('')
    setResult(null)
    try {
      const response = await api.post('/ai/classify-complaint', {
        complaint_text: complaintText.trim(),
        is_synthetic: confirmedSynthetic,
      })
      setResult(response.data)
    } catch (requestError) {
      const detail = requestError.response?.data?.detail
      setError(typeof detail === 'string' ? detail : 'Classification failed. Please try again.')
    } finally {
      setLoading(false)
    }
  }

  if (!token) {
    return <div className="content empty-state"><span className="empty-icon"><Icon name="spark" size={28} /></span><h2>Sign in to use AI intelligence</h2><p>Only authenticated users can classify synthetic examples.</p><button className="primary-button" onClick={() => setAuthMode('login')}>Sign in</button></div>
  }

  return (
    <div className="content intelligence-content">
      <section className="intelligence-notice">
        <span className="action-icon"><Icon name="spark" size={22} /></span>
        <div><strong>Synthetic examples only</strong><p>Do not enter real complaints, names, contact details, addresses, tracking numbers, or documents. AI output is advisory and is not an official decision.</p></div>
      </section>
      <form className="intelligence-form" onSubmit={classify}>
        <div className="section-heading intelligence-heading"><div><span className="card-kicker">AI-assisted triage</span><h2>Classify a fictional civic issue</h2></div></div>
        <label htmlFor="synthetic-complaint">Synthetic complaint description</label>
        <textarea
          id="synthetic-complaint"
          value={complaintText}
          onChange={event => setComplaintText(event.target.value)}
          minLength="10"
          maxLength="1000"
          placeholder="Example: A fictional neighborhood has had no running water for two days."
          required
        />
        <label className="synthetic-confirmation"><input type="checkbox" checked={confirmedSynthetic} onChange={event => setConfirmedSynthetic(event.target.checked)} required /><span>I confirm this example is fictional and contains no personal or identifying information.</span></label>
        <button className="primary-button" disabled={loading || !confirmedSynthetic}><Icon name="spark" size={18} />{loading ? 'Classifying…' : 'Classify example'}</button>
        {error && <div className="classification-error" role="alert">{error}</div>}
      </form>

      {result && (
        <section className="classification-result" aria-live="polite">
          <div className="result-title"><div><span className="card-kicker">Recommendation</span><h2>Classification result</h2></div><span className={`result-state ${result.processing_status}`}>{result.processing_status === 'model' ? 'AI-assisted' : 'Safe fallback'}</span></div>
          <div className="result-grid">
            <div className="result-field"><span>Category</span><strong>{result.category}</strong></div>
            <div className="result-field"><span>Recommended department</span><strong>{result.recommended_department}</strong></div>
            <div className="result-field"><span>Priority</span><strong className={`priority-value ${result.priority.toLowerCase()}`}>{result.priority}</strong></div>
            <div className="result-field"><span>Confidence</span><strong>{Math.round(result.confidence * 100)}%</strong></div>
          </div>
          <div className="result-copy"><h3>Summary</h3><p>{result.summary}</p></div>
          <div className="result-copy"><h3>Recommended action</h3><p>{result.recommended_action}</p></div>
          <p className="advisory-note">Recommendation only. An authorized public service official must review and make any official decision.</p>
        </section>
      )}
    </div>
  )
}

function CitizenAssistant({ token, setAuthMode }) {
  const [question, setQuestion] = useState('')
  const [messages, setMessages] = useState([])
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  async function ask(event) {
    event.preventDefault()
    const submittedQuestion = question.trim()
    if (!submittedQuestion || loading) return
    setLoading(true)
    setError('')
    setQuestion('')
    setMessages(current => [...current, { role: 'citizen', text: submittedQuestion }])
    try {
      const response = await api.post('/ai/assistant', { question: submittedQuestion })
      setMessages(current => [...current, { role: 'assistant', ...response.data }])
    } catch (requestError) {
      const detail = requestError.response?.data?.detail
      setError(typeof detail === 'string' ? detail : 'The assistant is unavailable. Please try again.')
    } finally {
      setLoading(false)
    }
  }

  if (!token) {
    return <div className="content empty-state"><span className="empty-icon"><Icon name="spark" size={28} /></span><h2>Sign in to use the citizen assistant</h2><p>The assistant can help with public scheme information and CivicAI service guidance.</p><button className="primary-button" onClick={() => setAuthMode('login')}>Sign in</button></div>
  }

  return (
    <div className="content assistant-content">
      <section className="intelligence-notice">
        <span className="action-icon"><Icon name="spark" size={22} /></span>
        <div><strong>Approved information only</strong><p>Answers use active CivicAI scheme records and service guidance. Do not enter personal information, complaint descriptions, or tracking numbers. Conversations are not saved.</p></div>
      </section>
      <section className="assistant-panel" aria-label="Citizen assistant">
        <div className="section-heading"><div><span className="card-kicker">CivicAI guide</span><h2>How can I help?</h2></div><button className="text-button" onClick={() => { setMessages([]); setError('') }} disabled={loading}>New chat</button></div>
        <div className="assistant-messages" aria-live="polite">
          {messages.length === 0 && <p className="assistant-empty">Ask about listed schemes, application instructions, complaint registration or tracking, or department assignment.</p>}
          {messages.map((message, index) => (
            <article className={`assistant-message ${message.role}`} key={`${index}-${message.role}`}>
              <p>{message.text || message.answer}</p>
              {message.sources?.length > 0 && <ul className="assistant-sources">{message.sources.map(source => <li key={`${source.title}-${source.url || ''}`}>{source.url ? <a href={source.url} target="_blank" rel="noreferrer">{source.title} (official source)</a> : source.title}</li>)}</ul>}
              {message.disclaimer && <small>{message.disclaimer}</small>}
            </article>
          ))}
          {loading && <p className="loading" role="status">Finding approved information…</p>}
        </div>
        {error && <div className="classification-error" role="alert">{error}</div>}
        <form className="assistant-form" onSubmit={ask}>
          <label htmlFor="assistant-question">Your question</label>
          <textarea id="assistant-question" value={question} onChange={event => setQuestion(event.target.value)} maxLength="500" rows="3" placeholder="For example: How do I track a complaint?" required />
          <button className="primary-button" type="submit" disabled={loading || question.trim().length < 3}><Icon name="arrow" size={17} />{loading ? 'Thinking…' : 'Ask assistant'}</button>
        </form>
      </section>
    </div>
  )
}

function ComplaintCard({ item, onStatusChange }) {
  const [status, setStatus] = useState(item.status)
  const [history, setHistory] = useState([])
  const [showTimeline, setShowTimeline] = useState(false)
  const [remark, setRemark] = useState('')
  const [resolutionNote, setResolutionNote] = useState('')
  const user = JSON.parse(localStorage.getItem('civicai_user') || 'null')
  const canManage = user && ['officer', 'admin'].includes(user.role)

  async function loadHistory() {
    if (!showTimeline && history.length === 0) {
      try {
        const response = await api.get(`/complaints/${item.id}/history`)
        setHistory(response.data)
      } catch {
        setHistory([])
      }
    }
    setShowTimeline(current => !current)
  }

  return (
    <article className="complaint-card">
      <div className="complaint-status-line"><span className={`status-badge ${item.status}`}>{statusLabels[item.status] || item.status}</span><span className="tracking-number">{item.tracking_number}</span></div>
      <h3>{item.title}</h3>
      <p>{item.description}</p>
      <div className="complaint-meta">
        <span><strong>Priority</strong> {item.priority}</span>
        <span><strong>Department</strong> {item.department?.department_name || item.recommended_department?.department_name || 'To be assigned'}</span>
        <span>{new Date(item.created_at).toLocaleDateString()}</span>
      </div>
      <button className="text-button timeline-button" onClick={loadHistory}>{showTimeline ? 'Hide timeline' : 'View status timeline'} <Icon name="arrow" size={16} /></button>
      {showTimeline && <div className="complaint-timeline">{history.length === 0 ? <p>No status history available.</p> : history.map(entry => <div className="timeline-entry" key={entry.id}><span></span><div><strong>{statusLabels[entry.to_status] || entry.to_status}</strong><small>{new Date(entry.created_at).toLocaleString()}</small></div></div>)}</div>}
      {canManage && (
        <div className="workflow-control">
          <div className="status-control">
            <select value={status} onChange={event => setStatus(event.target.value)}>{Object.entries(statusLabels).map(([value, label]) => <option key={value} value={value}>{label}</option>)}</select>
            <button className="secondary-button" onClick={() => onStatusChange(item.id, status, remark, resolutionNote)}>Update</button>
          </div>
          <label>Officer remark<textarea value={remark} onChange={event => setRemark(event.target.value)} maxLength="2000" placeholder="Internal investigation or action note" /></label>
          {['resolved','closed'].includes(status) && <label>Resolution note<textarea value={resolutionNote} onChange={event => setResolutionNote(event.target.value)} maxLength="10000" minLength="10" placeholder="Required before resolving or closing" /></label>}
        </div>
      )}
    </article>
  )
}

function ServiceDirectory({ token, user, setAuthMode, toast }) {
  const isAdmin = user?.role === 'admin'
  const [services, setServices] = useState([])
  const [adminServices, setAdminServices] = useState([])
  const [adminDepartments, setAdminDepartments] = useState([])
  const [categoryOptions, setCategoryOptions] = useState([])
  const [query, setQuery] = useState('')
  const [category, setCategory] = useState('')
  const [loading, setLoading] = useState(false)
  const [directoryError, setDirectoryError] = useState('')
  const [managementError, setManagementError] = useState('')
  const [selected, setSelected] = useState(null)
  const [editingServiceId, setEditingServiceId] = useState(null)
  const [editingDepartmentId, setEditingDepartmentId] = useState(null)
  const [serviceForm, setServiceForm] = useState({
    department_id: '',
    name: '',
    category: '',
    description: '',
    eligibility_information: '',
    required_documents: '',
    application_procedure: '',
    source_url: '',
    is_active: true,
  })
  const [departmentForm, setDepartmentForm] = useState({
    department_name: '',
    description: '',
    is_active: true,
  })

  const loadDirectory = useCallback(async (search = '', categoryFilter = '') => {
    setLoading(true)
    setDirectoryError('')
    try {
      const params = { limit: 100 }
      if (search.trim()) params.q = search.trim()
      if (categoryFilter) params.category = categoryFilter
      const response = await api.get('/services/', { params })
      setServices(response.data)
      if (!search.trim() && !categoryFilter) {
        setCategoryOptions([...new Set(response.data.map(service => service.category))].sort())
      }
    } catch (requestError) {
      const detail = requestError.response?.data?.detail
      setDirectoryError(typeof detail === 'string' ? detail : 'Unable to load government services.')
    } finally {
      setLoading(false)
    }
  }, [])

  const loadAdminCatalog = useCallback(async () => {
    if (!isAdmin) return
    try {
      const [serviceResponse, departmentResponse] = await Promise.all([
        api.get('/services/admin'),
        api.get('/services/departments/admin'),
      ])
      setAdminServices(serviceResponse.data)
      setAdminDepartments(departmentResponse.data)
    } catch (requestError) {
      const detail = requestError.response?.data?.detail
      setManagementError(typeof detail === 'string' ? detail : 'Unable to load catalog management data.')
    }
  }, [isAdmin])

  useEffect(() => {
    if (!token) return
    const timer = setTimeout(() => {
      loadDirectory()
      loadAdminCatalog()
    }, 0)
    return () => clearTimeout(timer)
  }, [token, loadDirectory, loadAdminCatalog])

  async function refreshCatalog() {
    await loadDirectory(query, category)
    await loadAdminCatalog()
  }

  function resetServiceForm() {
    setEditingServiceId(null)
    setServiceForm({
      department_id: '',
      name: '',
      category: '',
      description: '',
      eligibility_information: '',
      required_documents: '',
      application_procedure: '',
      source_url: '',
      is_active: true,
    })
  }

  function editService(service) {
    setEditingServiceId(service.id)
    setServiceForm({
      department_id: String(service.department_id),
      name: service.name,
      category: service.category,
      description: service.description,
      eligibility_information: service.eligibility_information,
      required_documents: service.required_documents.join('\n'),
      application_procedure: service.application_procedure,
      source_url: service.source_url,
      is_active: service.is_active,
    })
    setManagementError('')
  }

  async function saveService(event) {
    event.preventDefault()
    setManagementError('')
    const payload = {
      department_id: Number(serviceForm.department_id),
      name: serviceForm.name.trim(),
      category: serviceForm.category.trim(),
      description: serviceForm.description.trim(),
      eligibility_information: serviceForm.eligibility_information.trim(),
      required_documents: serviceForm.required_documents.split(/\r?\n/).map(document => document.trim()).filter(Boolean),
      application_procedure: serviceForm.application_procedure.trim(),
      source_url: serviceForm.source_url.trim(),
    }
    if (editingServiceId !== null) payload.is_active = serviceForm.is_active
    try {
      if (editingServiceId === null) {
        await api.post('/services/', payload)
        toast('Government service added.')
      } else {
        await api.put(`/services/${editingServiceId}`, payload)
        toast('Government service updated.')
      }
      resetServiceForm()
      await refreshCatalog()
    } catch (requestError) {
      const detail = requestError.response?.data?.detail
      setManagementError(typeof detail === 'string' ? detail : 'Unable to save government service.')
    }
  }

  async function deactivateService(service) {
    if (!window.confirm(`Deactivate ${service.name}?`)) return
    try {
      await api.delete(`/services/${service.id}`)
      toast('Government service deactivated.')
      await refreshCatalog()
    } catch {
      setManagementError('Unable to deactivate government service.')
    }
  }

  function editDepartment(department) {
    setEditingDepartmentId(department.id)
    setDepartmentForm({
      department_name: department.department_name,
      description: department.description || '',
      is_active: department.is_active,
    })
    setManagementError('')
  }

  async function saveDepartment(event) {
    event.preventDefault()
    setManagementError('')
    const payload = {
      department_name: departmentForm.department_name.trim(),
      description: departmentForm.description.trim() || null,
    }
    if (editingDepartmentId !== null) payload.is_active = departmentForm.is_active
    try {
      if (editingDepartmentId === null) {
        await api.post('/services/departments', payload)
        toast('Department added.')
      } else {
        await api.put(`/services/departments/${editingDepartmentId}`, payload)
        toast('Department updated.')
      }
      setEditingDepartmentId(null)
      setDepartmentForm({ department_name: '', description: '', is_active: true })
      await refreshCatalog()
    } catch (requestError) {
      const detail = requestError.response?.data?.detail
      setManagementError(typeof detail === 'string' ? detail : 'Unable to save department.')
    }
  }

  async function deactivateDepartment(department) {
    if (!window.confirm(`Deactivate ${department.department_name}? Its services will be hidden.`)) return
    try {
      await api.delete(`/services/departments/${department.id}`)
      toast('Department deactivated.')
      await refreshCatalog()
    } catch {
      setManagementError('Unable to deactivate department.')
    }
  }

  if (!token) {
    return <div className="content empty-state"><span className="empty-icon"><Icon name="grid" size={28} /></span><h2>Sign in to browse government services</h2><p>Service listings are available to authenticated citizens.</p><button className="primary-button" onClick={() => setAuthMode('login')}>Sign in</button></div>
  }

  const categories = isAdmin
    ? [...new Set(adminServices.map(service => service.category))].sort()
    : categoryOptions
  const activeDepartments = adminDepartments.filter(department => department.is_active)

  return (
    <div className="content services-content">
      <form className="service-search" onSubmit={event => { event.preventDefault(); loadDirectory(query, category) }}>
        <Icon name="search" size={20} />
        <input value={query} onChange={event => setQuery(event.target.value)} placeholder="Search services, departments, or requirements" />
        <select aria-label="Filter by category" value={category} onChange={event => setCategory(event.target.value)}>
          <option value="">All categories</option>
          {categories.map(option => <option key={option} value={option}>{option}</option>)}
        </select>
        <button className="primary-button" type="submit">Search</button>
      </form>

      <div className="section-heading">
        <div><span className="card-kicker">Approved public catalog</span><h2>Government services</h2></div>
        <span className="result-count">{services.length} results</span>
      </div>
      {directoryError && <div className="classification-error" role="alert">{directoryError}</div>}
      {loading ? <div className="loading">Loading services…</div> : services.length === 0 ? <div className="empty-inline"><p>No services matched your search.</p></div> :
        <div className="service-grid">{services.map(service => (
          <article className="service-card" key={service.id}>
            <div className="service-card-meta"><span className="category-badge">{service.category}</span><small>{service.department.department_name}</small></div>
            <h3>{service.name}</h3>
            <p>{service.description}</p>
            <button className="text-button" onClick={() => setSelected(service)}>View service details <Icon name="arrow" size={16} /></button>
          </article>
        ))}</div>}

      {selected && <ServiceDetailModal service={selected} onClose={() => setSelected(null)} />}

      {isAdmin && (
        <section className="service-admin">
          <div className="section-heading"><div><span className="card-kicker">Administrator tools</span><h2>Manage service directory</h2></div><button className="text-button" onClick={refreshCatalog}>Refresh catalog</button></div>
          {managementError && <div className="classification-error" role="alert">{managementError}</div>}
          <div className="service-admin-grid">
            <form className="catalog-form" onSubmit={saveDepartment}>
              <h3>{editingDepartmentId === null ? 'Add department' : 'Edit department'}</h3>
              <label>Department name<input value={departmentForm.department_name} onChange={event => setDepartmentForm({ ...departmentForm, department_name: event.target.value })} maxLength="150" minLength="2" required /></label>
              <label>Public description<textarea value={departmentForm.description} onChange={event => setDepartmentForm({ ...departmentForm, description: event.target.value })} maxLength="10000" rows="3" /></label>
              {editingDepartmentId !== null && <label className="catalog-checkbox"><input type="checkbox" checked={departmentForm.is_active} onChange={event => setDepartmentForm({ ...departmentForm, is_active: event.target.checked })} /> Active department</label>}
              <div className="catalog-form-actions"><button className="primary-button" type="submit">{editingDepartmentId === null ? 'Add department' : 'Save department'}</button>{editingDepartmentId !== null && <button className="secondary-button" type="button" onClick={() => { setEditingDepartmentId(null); setDepartmentForm({ department_name: '', description: '', is_active: true }) }}>Cancel</button>}</div>
              <div className="catalog-admin-list">
                {adminDepartments.map(department => <div className="catalog-admin-row" key={department.id}><div><strong>{department.department_name}</strong><small>{department.is_active ? 'Active' : 'Inactive'}</small></div><button className="text-button" type="button" onClick={() => editDepartment(department)}>Edit</button>{department.is_active && <button className="text-button danger-text" type="button" onClick={() => deactivateDepartment(department)}>Deactivate</button>}</div>)}
              </div>
            </form>

            <form className="catalog-form" onSubmit={saveService}>
              <h3>{editingServiceId === null ? 'Add government service' : 'Edit government service'}</h3>
              <label>Department<select value={serviceForm.department_id} onChange={event => setServiceForm({ ...serviceForm, department_id: event.target.value })} required><option value="">Select a department</option>{activeDepartments.map(department => <option key={department.id} value={department.id}>{department.department_name}</option>)}</select></label>
              <label>Service name<input value={serviceForm.name} onChange={event => setServiceForm({ ...serviceForm, name: event.target.value })} maxLength="200" minLength="2" required /></label>
              <label>Category<input value={serviceForm.category} onChange={event => setServiceForm({ ...serviceForm, category: event.target.value })} maxLength="100" minLength="2" required /></label>
              <label>Description<textarea value={serviceForm.description} onChange={event => setServiceForm({ ...serviceForm, description: event.target.value })} maxLength="10000" rows="3" required /></label>
              <label>Eligibility information<textarea value={serviceForm.eligibility_information} onChange={event => setServiceForm({ ...serviceForm, eligibility_information: event.target.value })} maxLength="10000" rows="3" required /></label>
              <label>Required documents (one per line)<textarea value={serviceForm.required_documents} onChange={event => setServiceForm({ ...serviceForm, required_documents: event.target.value })} maxLength="10000" rows="3" /></label>
              <label>Application procedure<textarea value={serviceForm.application_procedure} onChange={event => setServiceForm({ ...serviceForm, application_procedure: event.target.value })} maxLength="10000" rows="3" required /></label>
              <label>Official HTTPS source URL<input type="url" value={serviceForm.source_url} onChange={event => setServiceForm({ ...serviceForm, source_url: event.target.value })} placeholder="https://…" required /></label>
              {editingServiceId !== null && <label className="catalog-checkbox"><input type="checkbox" checked={serviceForm.is_active} onChange={event => setServiceForm({ ...serviceForm, is_active: event.target.checked })} /> Active service</label>}
              <div className="catalog-form-actions"><button className="primary-button" type="submit">{editingServiceId === null ? 'Add service' : 'Save service'}</button>{editingServiceId !== null && <button className="secondary-button" type="button" onClick={resetServiceForm}>Cancel</button>}</div>
              <div className="catalog-admin-list">
                {adminServices.map(service => <div className="catalog-admin-row" key={service.id}><div><strong>{service.name}</strong><small>{service.department.department_name} · Service {service.is_active ? 'active' : 'inactive'} · Department {service.department.is_active ? 'active' : 'inactive'}</small></div><button className="text-button" type="button" onClick={() => editService(service)}>Edit</button>{service.is_active && <button className="text-button danger-text" type="button" onClick={() => deactivateService(service)}>Deactivate</button>}</div>)}
              </div>
            </form>
          </div>
        </section>
      )}
    </div>
  )
}

function ServiceDetailModal({ service, onClose }) {
  return (
    <div className="modal-backdrop" onMouseDown={event => event.target === event.currentTarget && onClose()}>
      <article className="scheme-modal service-detail-modal">
        <button className="modal-close" onClick={onClose}>×</button>
        <span className="category-badge">{service.category}</span>
        <h2>{service.name}</h2>
        <p><strong>Department:</strong> {service.department.department_name}</p>
        {service.department.description && <p>{service.department.description}</p>}
        <p>{service.description}</p>
        <div className="scheme-detail"><h3>Eligibility information</h3><p>{service.eligibility_information}</p></div>
        <div className="scheme-detail"><h3>Required documents</h3>{service.required_documents.length ? <ul>{service.required_documents.map((document, index) => <li key={index}>{document}</li>)}</ul> : <p>No documents are listed in the approved record.</p>}</div>
        <div className="scheme-detail"><h3>Application procedure</h3><p>{service.application_procedure}</p></div>
        <a className="primary-button" href={service.source_url} target="_blank" rel="noopener noreferrer">Open official service source <Icon name="arrow" size={17} /></a>
      </article>
    </div>
  )
}

function SchemeApplications({ token, user, setAuthMode, toast }) {
  const isCitizen = user?.role === 'citizen'
  const isOfficer = user?.role === 'officer'
  const isAdmin = user?.role === 'admin'
  const [applications, setApplications] = useState([])
  const [officers, setOfficers] = useState([])
  const [statusFilter, setStatusFilter] = useState('')
  const [selectedId, setSelectedId] = useState(null)
  const [selected, setSelected] = useState(null)
  const [history, setHistory] = useState([])
  const [assignedOfficerId, setAssignedOfficerId] = useState('')
  const [officerRemark, setOfficerRemark] = useState('')
  const [informationRequest, setInformationRequest] = useState('')
  const [internalRemark, setInternalRemark] = useState('')
  const [citizenResponse, setCitizenResponse] = useState('')
  const [documentStats, setDocumentStats] = useState(null)
  const [documentActivity, setDocumentActivity] = useState([])
  const [loading, setLoading] = useState(false)
  const [detailsLoading, setDetailsLoading] = useState(false)
  const [actionLoading, setActionLoading] = useState(false)
  const [error, setError] = useState('')
  const detailsRequest = useRef(0)

  const loadApplications = useCallback(async () => {
    if (!token) return
    setLoading(true)
    setError('')
    try {
      let endpoint = '/scheme-applications/'
      let params
      if (isOfficer) endpoint = '/scheme-applications/officer/assigned'
      if (isAdmin) {
        endpoint = '/scheme-applications/admin'
        params = statusFilter ? { status: statusFilter } : undefined
      }
      const response = await api.get(endpoint, { params })
      setApplications(response.data)
    } catch (requestError) {
      const detail = requestError.response?.data?.detail
      setError(typeof detail === 'string' ? detail : 'Unable to load scheme applications.')
    } finally {
      setLoading(false)
    }
  }, [isAdmin, isOfficer, statusFilter, token])

  const loadDocumentOverview = useCallback(async () => {
    if (!token || !isAdmin) return
    try {
      const [statisticsResponse, activityResponse] = await Promise.all([
        api.get('/scheme-applications/admin/documents/statistics'),
        api.get('/scheme-applications/admin/documents/activity', { params: { limit: 10 } }),
      ])
      setDocumentStats(statisticsResponse.data)
      setDocumentActivity(activityResponse.data)
    } catch {
      setError('Unable to load document monitoring information.')
    }
  }, [isAdmin, token])

  async function openApplication(applicationId) {
    const requestId = detailsRequest.current + 1
    detailsRequest.current = requestId
    setSelectedId(applicationId)
    setSelected(null)
    setHistory([])
    setError('')
    setDetailsLoading(true)
    try {
      const [applicationResponse, historyResponse] = await Promise.all([
        api.get(`/scheme-applications/${applicationId}`),
        api.get(`/scheme-applications/${applicationId}/history`),
      ])
      if (requestId !== detailsRequest.current) return
      setSelected(applicationResponse.data)
      setHistory(historyResponse.data)
      setAssignedOfficerId(applicationResponse.data.assigned_officer_id ? String(applicationResponse.data.assigned_officer_id) : '')
    } catch (requestError) {
      if (requestId !== detailsRequest.current) return
      const detail = requestError.response?.data?.detail
      setError(typeof detail === 'string' ? detail : 'Unable to load application details.')
    } finally {
      if (requestId === detailsRequest.current) setDetailsLoading(false)
    }
  }

  function closeApplication() {
    detailsRequest.current += 1
    setSelectedId(null)
    setSelected(null)
    setHistory([])
    setDetailsLoading(false)
  }

  useEffect(() => {
    if (token) {
      const timer = setTimeout(() => loadApplications(), 0)
      return () => clearTimeout(timer)
    }
  }, [loadApplications, token])

  useEffect(() => {
    if (token && isAdmin) {
      api.get('/scheme-applications/admin/officers')
        .then(response => setOfficers(response.data))
        .catch(() => setError('Unable to load the officer assignment list.'))
    }
  }, [isAdmin, token])

  useEffect(() => {
    if (token && isAdmin) {
      const timer = setTimeout(loadDocumentOverview, 0)
      return () => clearTimeout(timer)
    }
  }, [isAdmin, loadDocumentOverview, token])

  useEffect(() => {
    return () => {
      detailsRequest.current += 1
    }
  }, [])

  async function refreshSelected() {
    await loadApplications()
    if (selectedId !== null) await openApplication(selectedId)
  }

  async function runAction(request, successMessage) {
    setActionLoading(true)
    setError('')
    try {
      await request()
      toast(successMessage)
      await refreshSelected()
      setOfficerRemark('')
      setInformationRequest('')
      setInternalRemark('')
      setCitizenResponse('')
    } catch (requestError) {
      const detail = requestError.response?.data?.detail
      setError(typeof detail === 'string' ? detail : 'Unable to update the application.')
    } finally {
      setActionLoading(false)
    }
  }

  if (!token || !user) {
    return <div className="content empty-state"><span className="empty-icon"><Icon name="file" size={28} /></span><h2>Sign in to track scheme applications</h2><p>Your CivicAI tracking records are private to your account.</p><button className="primary-button" onClick={() => setAuthMode('login')}>Sign in</button></div>
  }

  const roleHeading = isOfficer ? 'Assigned scheme reviews' : isAdmin ? 'Scheme application monitor' : 'My scheme applications'
  const roleDescription = isOfficer
    ? 'Only applications assigned to your officer account appear here.'
    : isAdmin
      ? 'Monitor tracking records and assign submitted applications to active officers.'
      : 'Review your CivicAI tracking references, status history, and information requests.'

  return (
    <div className="content applications-content">
      <section className="applications-intro">
        <div><span className="card-kicker">Scheme application tracking</span><h2>{roleHeading}</h2><p>{roleDescription}</p></div>
        <p className="application-disclaimer">CivicAI tracks review status; it does not file an application with an external government portal. Upload only documents requested for this scheme, and never share account passwords.</p>
      </section>
      {isAdmin && <label className="application-filter">Filter by status<select value={statusFilter} onChange={event => setStatusFilter(event.target.value)}><option value="">All statuses</option>{Object.entries(applicationStatusLabels).map(([value, label]) => <option key={value} value={value}>{label}</option>)}</select></label>}
      {error && <div className="classification-error" role="alert">{error}</div>}
      {isAdmin && documentStats && (
        <section className="document-admin-overview">
          <div className="section-heading"><div><span className="card-kicker">Private uploads</span><h2>Document monitoring</h2></div><div><span>{documentStats.total_documents} documents</span><button className="text-button" onClick={loadDocumentOverview}>Refresh</button></div></div>
          <div className="document-stat-grid">
            {Object.entries(documentStats.status_counts).map(([status, count]) => <div key={status}><strong>{count}</strong><span>{status.replaceAll('_', ' ').toLowerCase()}</span></div>)}
          </div>
          <p className="document-security-note">Security scan states: {Object.entries(documentStats.security_scan_counts).map(([status, count]) => `${status.replaceAll('_', ' ').toLowerCase()}: ${count}`).join(' · ')}</p>
          <h3>Recent document activity</h3>
          {documentActivity.length === 0 ? <p>No document activity recorded.</p> : (
            <ul className="document-activity-list">
              {documentActivity.map(event => <li key={event.id}><strong>{event.event_type.replaceAll('_', ' ')}</strong><span>{event.document_type} · {event.application_reference_number} · actor #{event.actor_user_id}</span><small>{new Date(event.created_at).toLocaleString()}</small></li>)}
            </ul>
          )}
        </section>
      )}
      <div className="application-layout">
        <section className="application-list" aria-label="Scheme applications">
          <div className="section-heading"><div><span className="card-kicker">{applications.length} records</span><h2>Applications</h2></div><button className="text-button" onClick={loadApplications} disabled={loading}>{loading ? 'Loading…' : 'Refresh'}</button></div>
          {loading ? <div className="loading">Loading applications…</div> : applications.length === 0 ? <div className="empty-inline"><p>No scheme applications found.</p></div> : applications.map(application => (
            <button type="button" className={selectedId === application.id ? 'application-row selected' : 'application-row'} key={application.id} onClick={() => openApplication(application.id)}>
              <span><strong>{application.scheme_name}</strong><small>{application.reference_number}</small></span>
              <span className={`application-status status-${application.status.toLowerCase()}`}>{applicationStatusLabels[application.status]}</span>
            </button>
          ))}
        </section>

        <section className="application-detail-panel" aria-live="polite">
          {detailsLoading ? <div className="loading">Loading application details…</div> : !selected ? <div className="empty-inline"><p>Select an application to view its timeline and available actions.</p></div> : (
            <>
              <button className="text-button application-back-button" onClick={closeApplication}>All applications</button>
              <div className="application-detail-heading"><div><span className="card-kicker">{selected.reference_number}</span><h2>{selected.scheme_name}</h2></div><span className={`application-status status-${selected.status.toLowerCase()}`}>{applicationStatusLabels[selected.status]}</span></div>
              <p className="application-dates">Created {new Date(selected.created_at).toLocaleString()}{selected.submitted_at ? ` · Submitted ${new Date(selected.submitted_at).toLocaleString()}` : ''}</p>

              {isCitizen && selected.status === 'DRAFT' && <button className="primary-button" disabled={actionLoading} onClick={() => runAction(() => api.post(`/scheme-applications/${selected.id}/submit`), 'Tracking record submitted.')}>{actionLoading ? 'Submitting…' : 'Submit tracking record'}</button>}

              {isAdmin && selected.status !== 'DRAFT' && !['APPROVED', 'REJECTED'].includes(selected.status) && (
                <form className="application-action-form" onSubmit={event => { event.preventDefault(); if (assignedOfficerId) runAction(() => api.post(`/scheme-applications/${selected.id}/assign`, { officer_id: Number(assignedOfficerId) }), 'Application assigned.') }}>
                  <label>Assign to active officer<select value={assignedOfficerId} onChange={event => setAssignedOfficerId(event.target.value)} required><option value="">Choose an officer</option>{officers.map(officer => <option key={officer.id} value={officer.id}>{officer.name}{officer.department_name ? ` · ${officer.department_name}` : ''}</option>)}</select></label>
                  <button className="secondary-button" type="submit" disabled={actionLoading || !assignedOfficerId || Number(assignedOfficerId) === selected.assigned_officer_id}>{actionLoading ? 'Saving…' : 'Assign application'}</button>
                </form>
              )}

              {isOfficer && selected.status === 'SUBMITTED' && (
                <div className="application-action-form"><label>Review remark<textarea value={officerRemark} onChange={event => setOfficerRemark(event.target.value)} maxLength="2000" required /></label><button className="primary-button" disabled={actionLoading || !officerRemark.trim()} onClick={() => runAction(() => api.patch(`/scheme-applications/${selected.id}/status`, { status: 'UNDER_REVIEW', remark: officerRemark }), 'Review started.')}>Start review</button></div>
              )}

              {(isOfficer || isAdmin) && selected.status === 'UNDER_REVIEW' && (
                <div className="application-review-tools">
                  <label>Internal officer remark<textarea value={officerRemark} onChange={event => setOfficerRemark(event.target.value)} maxLength="2000" placeholder="Visible to assigned officers and administrators" /></label>
                  <label>Information request for citizen<textarea value={informationRequest} onChange={event => setInformationRequest(event.target.value)} maxLength="4000" placeholder="Describe what is needed; citizens can upload supporting documents in the private document section." /></label>
                  <label>Internal note for information request<textarea value={internalRemark} onChange={event => setInternalRemark(event.target.value)} maxLength="2000" /></label>
                  <div className="application-action-buttons">
                    <button className="secondary-button" disabled={actionLoading || !informationRequest.trim()} onClick={() => runAction(() => api.post(`/scheme-applications/${selected.id}/additional-information`, { message: informationRequest, internal_remark: internalRemark || null }), 'Information request sent.')}>Request information</button>
                    <button className="primary-button" disabled={actionLoading || !officerRemark.trim()} onClick={() => runAction(() => api.patch(`/scheme-applications/${selected.id}/status`, { status: 'APPROVED', remark: officerRemark }), 'Application approved.')}>Approve</button>
                    <button className="danger-button" disabled={actionLoading || !officerRemark.trim()} onClick={() => runAction(() => api.patch(`/scheme-applications/${selected.id}/status`, { status: 'REJECTED', remark: officerRemark }), 'Application rejected.')}>Reject</button>
                  </div>
                </div>
              )}

              {isCitizen && selected.status === 'ADDITIONAL_INFORMATION_REQUIRED' && (
                <form className="application-action-form" onSubmit={event => { event.preventDefault(); runAction(() => api.post(`/scheme-applications/${selected.id}/additional-information/response`, { message: citizenResponse }), 'Your response was added to the tracking record.') }}>
                  <p className="application-request-message">{history.filter(entry => entry.event_type === 'additional_information_requested').slice(-1)[0]?.public_message || 'Additional information was requested.'}</p>
                  <label>Your response<textarea value={citizenResponse} onChange={event => setCitizenResponse(event.target.value)} maxLength="4000" required placeholder="Provide only the requested information. Use the private document section for requested files; never include passwords." /></label>
                  <button className="primary-button" type="submit" disabled={actionLoading || !citizenResponse.trim()}>{actionLoading ? 'Sending…' : 'Send response'}</button>
                </form>
              )}

              <ApplicationDocuments application={selected} user={user} toast={toast} onDocumentsUpdated={loadDocumentOverview} />

              <div className="application-timeline">
                <h3>Tracking timeline</h3>
                {history.map(entry => (
                  <article className="application-timeline-entry" key={entry.id}>
                    <span className="timeline-marker"></span>
                    <div><strong>{entry.event_type === 'status_updated' ? applicationStatusLabels[entry.to_status] : applicationEventLabels[entry.event_type]}</strong><small>{new Date(entry.created_at).toLocaleString()}</small>
                      {entry.public_message && <p>{entry.public_message}</p>}
                      {(isOfficer || isAdmin) && entry.internal_remark && <p className="internal-remark">{entry.internal_remark}</p>}
                    </div>
                  </article>
                ))}
              </div>
            </>
          )}
        </section>
      </div>
    </div>
  )
}

function ApplicationDocuments({ application, user, toast, onDocumentsUpdated }) {
  const isCitizen = user.role === 'citizen'
  const canReview = ['officer', 'admin'].includes(user.role)
  const canChange = isCitizen && !['APPROVED', 'REJECTED'].includes(application.status)
  const requiredTypes = application.required_documents?.length
    ? application.required_documents
    : ['Supporting document']
  const [documents, setDocuments] = useState([])
  const [files, setFiles] = useState({})
  const [replacementFiles, setReplacementFiles] = useState({})
  const [remarks, setRemarks] = useState({})
  const [historyById, setHistoryById] = useState({})
  const [loading, setLoading] = useState(false)
  const [actionId, setActionId] = useState(null)
  const [error, setError] = useState('')
  const documentRequest = useRef(0)

  const loadDocuments = useCallback(async () => {
    const requestId = documentRequest.current + 1
    documentRequest.current = requestId
    setLoading(true)
    setError('')
    try {
      const response = await api.get(`/scheme-applications/${application.id}/documents`)
      if (requestId !== documentRequest.current) return
      setDocuments(response.data)
    } catch (requestError) {
      if (requestId !== documentRequest.current) return
      const detail = requestError.response?.data?.detail
      setError(typeof detail === 'string' ? detail : 'Unable to load application documents.')
    } finally {
      if (requestId === documentRequest.current) setLoading(false)
    }
  }, [application.id])

  useEffect(() => {
    const timer = setTimeout(loadDocuments, 0)
    return () => {
      clearTimeout(timer)
      documentRequest.current += 1
    }
  }, [loadDocuments])

  async function uploadDocument(documentType, file, replacesDocumentId = null) {
    if (!file) return
    setActionId(replacesDocumentId || documentType)
    setError('')
    try {
      const formData = new FormData()
      formData.append('file', file)
      formData.append('document_type', documentType)
      if (replacesDocumentId) formData.append('replaces_document_id', replacesDocumentId)
      await api.post(`/scheme-applications/${application.id}/documents`, formData)
      toast('Document uploaded to the private application record.')
      if (replacesDocumentId) {
        setReplacementFiles(current => ({ ...current, [replacesDocumentId]: null }))
      } else {
        setFiles(current => ({ ...current, [documentType]: null }))
      }
      await loadDocuments()
      await onDocumentsUpdated?.()
    } catch (requestError) {
      const detail = requestError.response?.data?.detail
      setError(typeof detail === 'string' ? detail : 'Unable to upload the document.')
    } finally {
      setActionId(null)
    }
  }

  async function downloadDocument(item) {
    setActionId(item.id)
    setError('')
    try {
      const response = await api.get(
        `/scheme-applications/${application.id}/documents/${item.id}/download`,
        { responseType: 'blob' },
      )
      const url = window.URL.createObjectURL(response.data)
      const link = window.document.createElement('a')
      link.href = url
      link.download = `civicai-document-${item.id}${item.file_extension}`
      window.document.body.appendChild(link)
      link.click()
      link.remove()
      setTimeout(() => window.URL.revokeObjectURL(url), 1000)
    } catch (requestError) {
      const detail = requestError.response?.data?.detail
      setError(typeof detail === 'string' ? detail : 'Unable to download the document.')
    } finally {
      setActionId(null)
    }
  }

  async function withdrawDocument(item) {
    if (!window.confirm('Withdraw this document from the application?')) return
    setActionId(item.id)
    setError('')
    try {
      await api.post(
        `/scheme-applications/${application.id}/documents/${item.id}/withdraw`,
      )
      toast('Document withdrawn.')
      await loadDocuments()
      await onDocumentsUpdated?.()
    } catch (requestError) {
      const detail = requestError.response?.data?.detail
      setError(typeof detail === 'string' ? detail : 'Unable to withdraw the document.')
    } finally {
      setActionId(null)
    }
  }

  async function reviewDocument(item, status) {
    const remark = (remarks[item.id] || '').trim()
    if (status === 'REJECTED' && !remark) return
    setActionId(item.id)
    setError('')
    try {
      await api.post(
        `/scheme-applications/${application.id}/documents/${item.id}/review`,
        { status, remark: remark || null },
      )
      toast(status === 'VERIFIED' ? 'Document verified.' : 'Document rejected.')
      setRemarks(current => ({ ...current, [item.id]: '' }))
      await loadDocuments()
      await onDocumentsUpdated?.()
    } catch (requestError) {
      const detail = requestError.response?.data?.detail
      setError(typeof detail === 'string' ? detail : 'Unable to update document review.')
    } finally {
      setActionId(null)
    }
  }

  async function toggleHistory(item) {
    if (historyById[item.id]) {
      setHistoryById(current => ({ ...current, [item.id]: null }))
      return
    }
    setError('')
    try {
      const response = await api.get(
        `/scheme-applications/${application.id}/documents/${item.id}/history`,
      )
      setHistoryById(current => ({ ...current, [item.id]: response.data }))
    } catch (requestError) {
      const detail = requestError.response?.data?.detail
      setError(typeof detail === 'string' ? detail : 'Unable to load document history.')
    }
  }

  return (
    <section className="application-documents">
      <div className="section-heading">
        <div><span className="card-kicker">Private files</span><h3>Application documents</h3></div>
        <button className="text-button" onClick={loadDocuments} disabled={loading}>{loading ? 'Loading…' : 'Refresh'}</button>
      </div>
      <p className="document-security-note">PDF, PNG, and JPEG files only (10 MiB default limit). Uploads are stored privately and are available only to you, the assigned officer, and administrators. Upload only documents requested for this scheme.</p>
      {error && <div className="classification-error" role="alert">{error}</div>}
      {canChange && (
        <div className="document-upload-grid">
          {requiredTypes.map((documentType, index) => (
            <div className="document-upload-card" key={`${documentType}-${index}`}>
              <label>
                {documentType}
                <input
                  type="file"
                  accept=".pdf,.png,.jpg,.jpeg,application/pdf,image/png,image/jpeg"
                  onChange={event => setFiles(current => ({ ...current, [documentType]: event.target.files?.[0] || null }))}
                />
              </label>
              <button
                className="secondary-button"
                disabled={!files[documentType] || actionId === documentType}
                onClick={() => uploadDocument(documentType, files[documentType])}
              >
                {actionId === documentType ? 'Uploading…' : 'Upload document'}
              </button>
            </div>
          ))}
        </div>
      )}
      {loading ? <div className="loading">Loading documents…</div> : documents.length === 0 ? (
        <div className="empty-inline"><p>No documents have been uploaded for this application.</p></div>
      ) : (
        <div className="document-list">
          {documents.map(item => (
            <article className="document-card" key={item.id}>
              <div className="document-card-heading">
                <div><strong>{item.document_type}</strong><small>{item.file_extension.toUpperCase()} · {(item.size_bytes / 1024).toFixed(1)} KB · {new Date(item.created_at).toLocaleString()}</small></div>
                <span className={`application-status status-${item.status.toLowerCase()}`}>{item.status.replaceAll('_', ' ')}</span>
              </div>
              {item.security_scan_status === 'NOT_CONFIGURED' && <p className="document-security-warning">No malware scanner is configured. This file is pending security review and is not certified malware-free.</p>}
              {item.security_scan_status === 'ERROR' && <p className="document-security-warning">The configured scanner could not complete. This file is not certified malware-free.</p>}
              {item.security_scan_status === 'CLEAN' && <p className="document-security-note">The configured scanner reported clean; officer document verification is separate.</p>}
              {item.review_remark && <p className={item.status === 'REJECTED' ? 'document-rejection-reason' : 'document-security-note'}>{item.status === 'REJECTED' ? 'Reason: ' : 'Review note: '}{item.review_remark}</p>}
              {item.replaces_document_id && <small>Replacement for document #{item.replaces_document_id}</small>}
              <div className="document-actions">
                {item.status !== 'WITHDRAWN' && <button className="text-button" disabled={actionId === item.id} onClick={() => downloadDocument(item)}>Download</button>}
                <button className="text-button" onClick={() => toggleHistory(item)}>{historyById[item.id] ? 'Hide history' : 'History'}</button>
                {canChange && ['UPLOADED', 'PENDING_REVIEW', 'REJECTED'].includes(item.status) && <button className="text-button danger-text" disabled={actionId === item.id} onClick={() => withdrawDocument(item)}>Withdraw</button>}
              </div>
              {canChange && item.status === 'REJECTED' && (
                <div className="document-replacement">
                  <label>Choose a replacement file
                    <input
                      type="file"
                      accept=".pdf,.png,.jpg,.jpeg,application/pdf,image/png,image/jpeg"
                      onChange={event => setReplacementFiles(current => ({ ...current, [item.id]: event.target.files?.[0] || null }))}
                    />
                  </label>
                  <button
                    className="secondary-button"
                    disabled={!replacementFiles[item.id] || actionId === item.id}
                    onClick={() => uploadDocument(item.document_type, replacementFiles[item.id], item.id)}
                  >
                    {actionId === item.id ? 'Uploading…' : 'Replace rejected document'}
                  </button>
                </div>
              )}
              {canReview && ['UPLOADED', 'PENDING_REVIEW'].includes(item.status) && (
                <div className="document-review">
                  <label>Review remark
                    <textarea
                      value={remarks[item.id] || ''}
                      maxLength="2000"
                      onChange={event => setRemarks(current => ({ ...current, [item.id]: event.target.value }))}
                    />
                  </label>
                  <div className="document-actions">
                    <button className="secondary-button" disabled={actionId === item.id} onClick={() => reviewDocument(item, 'VERIFIED')}>Verify</button>
                    <button className="danger-button" disabled={actionId === item.id || !(remarks[item.id] || '').trim()} onClick={() => reviewDocument(item, 'REJECTED')}>Reject</button>
                  </div>
                </div>
              )}
              {historyById[item.id] && (
                <ol className="document-history">
                  {historyById[item.id].map(event => <li key={event.id}><strong>{event.event_type.replaceAll('_', ' ')}</strong><span>{event.from_status && `${event.from_status} → `}{event.to_status || ''}</span>{event.remark && <p>{event.remark}</p>}<small>{new Date(event.created_at).toLocaleString()}</small></li>)}
                </ol>
              )}
            </article>
          ))}
        </div>
      )}
    </section>
  )
}

function Schemes({ token, setAuthMode, setView, toast }) {
  const [schemes, setSchemes] = useState([])
  const [query, setQuery] = useState('')
  const [loading, setLoading] = useState(true)
  const [selected, setSelected] = useState(null)

  const loadSchemes = useCallback(async (searchQuery = '') => {
    setLoading(true)
    try {
      const response = await api.get(searchQuery.trim() ? '/schemes/search' : '/schemes/', {
        params: searchQuery.trim() ? { q: searchQuery.trim() } : {},
      })
      setSchemes(response.data)
    } catch {
      toast('Unable to load schemes.')
    } finally {
      setLoading(false)
    }
  }, [toast])

  const searchSchemes = useCallback(async (event) => {
    if (event) event.preventDefault()
    await loadSchemes(query)
  }, [loadSchemes, query])

  useEffect(() => {
    const timer = setTimeout(() => loadSchemes(), 0)
    return () => clearTimeout(timer)
  }, [loadSchemes])

  return (
    <div className="content">
      <form className="scheme-search" onSubmit={searchSchemes}>
        <Icon name="search" size={20} />
        <input value={query} onChange={event => setQuery(event.target.value)} placeholder="Search schemes by name or category" />
        <button className="primary-button" type="submit">Search</button>
      </form>
      <div className="section-heading scheme-heading"><div><span className="card-kicker">Available services</span><h2>Government schemes</h2></div><span className="result-count">{schemes.length} results</span></div>
      {loading ? <div className="loading">Loading schemes…</div> : schemes.length === 0 ? <div className="empty-inline"><p>No schemes matched your search.</p></div> :
        <div className="scheme-grid">{schemes.map(scheme => <SchemeCard key={scheme.id} scheme={scheme} onOpen={() => setSelected(scheme)} />)}</div>}
      {selected && <SchemeModal scheme={selected} token={token} setAuthMode={setAuthMode} setView={setView} toast={toast} onClose={() => setSelected(null)} />}
    </div>
  )
}

function SchemeCard({ scheme, onOpen }) {
  return (
    <article className="scheme-card">
      <div className="scheme-card-top"><span className="category-badge">{scheme.category}</span><span className={`verification ${scheme.verification_status}`}>{scheme.verification_status}</span></div>
      <h3>{scheme.name}</h3>
      <p>{scheme.description}</p>
      <button className="text-button" onClick={onOpen}>View details <Icon name="arrow" size={16} /></button>
    </article>
  )
}

function SchemeModal({ scheme, token, setAuthMode, setView, toast, onClose }) {
  const [profile, setProfile] = useState({ age: '', annual_income: '', state: '', gender: '', category: '' })
  const [assessment, setAssessment] = useState(null)
  const [assessmentError, setAssessmentError] = useState('')
  const [assessing, setAssessing] = useState(false)
  const [trackingApplicationId, setTrackingApplicationId] = useState(null)
  const [trackingLoading, setTrackingLoading] = useState(false)
  const [trackingError, setTrackingError] = useState('')

  async function startApplicationTracking() {
    if (!token) {
      setAuthMode('login')
      return
    }
    setTrackingLoading(true)
    setTrackingError('')
    try {
      let applicationId = trackingApplicationId
      if (applicationId === null) {
        const created = await api.post('/scheme-applications/', { scheme_id: scheme.id })
        applicationId = created.data.id
        setTrackingApplicationId(applicationId)
      }
      await api.post(`/scheme-applications/${applicationId}/submit`)
      toast('CivicAI application tracking started.')
      setView('applications')
    } catch (requestError) {
      const detail = requestError.response?.data?.detail
      setTrackingError(typeof detail === 'string' ? detail : 'Unable to start application tracking.')
    } finally {
      setTrackingLoading(false)
    }
  }

  async function assessEligibility(event) {
    event.preventDefault()
    setAssessing(true)
    setAssessment(null)
    setAssessmentError('')
    try {
      const response = await api.post(`/schemes/${scheme.id}/eligibility`, {
        age: Number(profile.age),
        annual_income: Number(profile.annual_income),
        state: profile.state.trim() || null,
        gender: profile.gender.trim() || null,
        category: profile.category.trim() || null,
        is_synthetic: true,
      })
      setAssessment(response.data)
    } catch (requestError) {
      const detail = requestError.response?.data?.detail
      setAssessmentError(typeof detail === 'string' ? detail : 'Sign in to assess synthetic eligibility.')
    } finally {
      setAssessing(false)
    }
  }

  return (
    <div className="modal-backdrop" onMouseDown={event => event.target === event.currentTarget && onClose()}>
      <article className="scheme-modal">
        <button className="modal-close" onClick={onClose}>×</button>
        <span className="category-badge">{scheme.category}</span>
        <h2>{scheme.name}</h2>
        <p>{scheme.description}</p>
        <div className="scheme-detail"><h3>Eligibility</h3><p>{scheme.eligibility_criteria}</p></div>
        <div className="scheme-detail"><h3>Required documents</h3>{scheme.required_documents?.length ? <ul>{scheme.required_documents.map((document, index) => <li key={index}>{document}</li>)}</ul> : <p>Not specified.</p>}</div>
        <div className="scheme-detail"><h3>How to apply</h3><p>{scheme.application_procedure}</p></div>
        <div className="eligibility-assessment">
          <h3>Synthetic eligibility assessment</h3>
          <p>Use fictional profile values only. This result is non-binding and does not guarantee eligibility.</p>
          <form onSubmit={assessEligibility}>
            <label>Age<input type="number" min="0" max="120" value={profile.age} onChange={event => setProfile({ ...profile, age: event.target.value })} required /></label>
            <label>Annual income<input type="number" min="0" value={profile.annual_income} onChange={event => setProfile({ ...profile, annual_income: event.target.value })} required /></label>
            <label>State<input value={profile.state} onChange={event => setProfile({ ...profile, state: event.target.value })} placeholder="Synthetic state" /></label>
            <button className="secondary-button" type="submit" disabled={assessing}>{assessing ? 'Assessing…' : 'Check synthetic eligibility'}</button>
          </form>
          {assessmentError && <div className="classification-error" role="alert">{assessmentError}</div>}
          {assessment && <div className="eligibility-result"><strong>{assessment.assessment.replaceAll('_', ' ')}</strong><p>{assessment.application_guidance}</p><small>{assessment.disclaimer}</small>{assessment.missing_criteria.length > 0 && <p><b>Missing or unconfirmed:</b> {assessment.missing_criteria.join(', ')}</p>}</div>}
        </div>
        <div className="application-tracking-start">
          <strong>Track your progress with CivicAI</strong>
          <p>This creates a CivicAI tracking record only. It does not submit an application to the government scheme portal.</p>
          <button className="secondary-button" type="button" onClick={startApplicationTracking} disabled={trackingLoading}>
            {trackingLoading ? 'Starting…' : trackingApplicationId ? 'Submit tracking record' : 'Start application tracking'}
          </button>
          {trackingError && <div className="classification-error" role="alert">{trackingError}</div>}
        </div>
        <a className="primary-button" href={scheme.source_url} target="_blank" rel="noreferrer">Visit official source <Icon name="arrow" size={17} /></a>
      </article>
    </div>
  )
}

export default App
