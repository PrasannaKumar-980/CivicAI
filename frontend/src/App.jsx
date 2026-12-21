import { useCallback, useEffect, useState } from 'react'
import axios from 'axios'
import './App.css'
import { TRANSLATIONS } from './i18n/translations'
import {
  FALLBACK_SCHEMES_CATALOG,
  NOTICE_UPDATES,
  QUICK_CATEGORY_TAGS,
  SCHEME_CATEGORIES,
  evaluateLocalEligibility,
  getSchemeLocalized,
} from './data/schemesCatalog'

const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000/api/v1'

const api = axios.create({ baseURL: API_URL })

let currentAuthToken = localStorage.getItem('civicai_token')

function readStoredUser() {
  const saved = localStorage.getItem('civicai_user')
  if (!saved) return null
  try {
    const parsed = JSON.parse(saved)
    return parsed && typeof parsed === 'object' ? parsed : null
  } catch {
    localStorage.removeItem('civicai_user')
    localStorage.removeItem('civicai_token')
    currentAuthToken = null
    return null
  }
}

api.interceptors.request.use(config => {
  if (currentAuthToken) {
    config.headers = config.headers || {}
    config.headers.Authorization = `Bearer ${currentAuthToken}`
  } else if (config.headers?.Authorization) {
    delete config.headers.Authorization
  }
  return config
})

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

const serviceRequestStatusLabels = {
  DRAFT: 'Draft',
  SUBMITTED: 'Submitted',
  UNDER_REVIEW: 'Under review',
  ADDITIONAL_INFORMATION_REQUIRED: 'Additional information required',
  RESUBMITTED: 'Resubmitted',
  IN_PROGRESS: 'In progress',
  COMPLETED: 'Completed',
  REJECTED: 'Rejected',
}

const serviceRequestEventLabels = {
  created: 'Draft created',
  submitted: 'Request submitted',
  assigned: 'Officer assignment updated',
  status_updated: 'Status updated',
  additional_information_requested: 'Additional information requested',
  additional_information_received: 'Additional information received',
  document_uploaded: 'Supporting document uploaded',
  document_downloaded: 'Supporting document accessed',
}

function App() {
  const [token, setToken] = useState(() => currentAuthToken)
  const [user, setUser] = useState(readStoredUser)
  const [activeView, setActiveView] = useState('dashboard')
  const [authMode, setAuthMode] = useState(null)
  const [toast, setToast] = useState('')
  const [serviceRequestServiceId, setServiceRequestServiceId] = useState(null)
  const [lang, setLang] = useState(() => {
    const saved = localStorage.getItem('civicai_lang')
    return saved === 'te' ? 'te' : 'en'
  })
  const [fontSize, setFontSize] = useState(() => {
    const saved = localStorage.getItem('civicai_font')
    return ['sm', 'md', 'lg'].includes(saved) ? saved : 'md'
  })
  const [schemeQuery, setSchemeQuery] = useState('')
  const [schemeCategory, setSchemeCategory] = useState('')
  const [navSearchInput, setNavSearchInput] = useState('')
  const [assistantInitialPrompt, setAssistantInitialPrompt] = useState('')
  const [assistantSessionKey, setAssistantSessionKey] = useState(0)

  const t = TRANSLATIONS[lang]

  useEffect(() => {
    localStorage.setItem('civicai_lang', lang)
    document.documentElement.lang = lang
  }, [lang])

  useEffect(() => {
    localStorage.setItem('civicai_font', fontSize)
    document.documentElement.classList.remove('font-sm', 'font-md', 'font-lg')
    document.documentElement.classList.add(`font-${fontSize}`)
  }, [fontSize])

  useEffect(() => {
    if (!toast) return
    const timer = setTimeout(() => setToast(''), 3500)
    return () => clearTimeout(timer)
  }, [toast])

  function login(data) {
    currentAuthToken = data.access_token
    setToken(data.access_token)
    setUser(data.user)
    localStorage.setItem('civicai_token', data.access_token)
    localStorage.setItem('civicai_user', JSON.stringify(data.user))
    setAuthMode(null)
    setToast(`${lang === 'te' ? 'స్వాగతం' : 'Welcome back'}, ${data.user.name}`)
  }

  function logout() {
    currentAuthToken = null
    setToken(null)
    setUser(null)
    localStorage.removeItem('civicai_token')
    localStorage.removeItem('civicai_user')
    setActiveView('dashboard')
  }

  const reauthenticate = useCallback(() => {
    currentAuthToken = null
    setToken(null)
    setUser(null)
    localStorage.removeItem('civicai_token')
    localStorage.removeItem('civicai_user')
    setAuthMode('login')
    setToast('Your session has expired. Please sign in again.')
  }, [])

  useEffect(() => {
    const interceptorId = api.interceptors.response.use(
      response => response,
      error => {
        const hadAuthHeader = Boolean(error.config?.headers?.Authorization)
        if (error.response?.status === 401 && hadAuthHeader) {
          reauthenticate()
        }
        return Promise.reject(error)
      },
    )
    return () => api.interceptors.response.eject(interceptorId)
  }, [reauthenticate])

  function openSchemesWith(category = '', query = '') {
    setSchemeCategory(category)
    setSchemeQuery(query)
    setActiveView('schemes')
  }

  function handleNavSearch(event) {
    event.preventDefault()
    openSchemesWith('', navSearchInput)
  }

  function openAssistantPrompt(promptText = '') {
    setAssistantInitialPrompt(promptText)
    setAssistantSessionKey(k => k + 1)
    setActiveView('assistant')
  }

  const userInitials = (user?.name || 'U')
    .split(' ')
    .filter(Boolean)
    .map(part => part[0])
    .join('')
    .slice(0, 2)

  return (
    <div className="portal-shell">
      <div className="tricolor-strip" aria-hidden="true" />
      <div className="utility-bar">
        <div className="utility-inner">
          <div className="utility-links">
            <span>{t.utility.govLabel}</span>
            <span className="utility-sep">|</span>
            <a href="#main-content">{t.utility.skipToMain}</a>
            <span className="utility-sep">|</span>
            <span>{t.utility.screenReader}</span>
          </div>
          <div className="utility-controls">
            <div className="lang-switch" role="group" aria-label="Language selector">
              <button
                type="button"
                className={`lang-pill ${lang === 'en' ? 'active' : ''}`}
                onClick={() => setLang('en')}
              >
                EN
              </button>
              <button
                type="button"
                className={`lang-pill ${lang === 'te' ? 'active' : ''}`}
                onClick={() => setLang('te')}
              >
                తెలుగు
              </button>
            </div>
            <div className="font-controls" role="group" aria-label="Text size">
              <button
                type="button"
                className={`font-btn ${fontSize === 'sm' ? 'active' : ''}`}
                aria-label={t.utility.fontDecrease}
                onClick={() => setFontSize('sm')}
              >
                A-
              </button>
              <button
                type="button"
                className={`font-btn ${fontSize === 'md' ? 'active' : ''}`}
                aria-label={t.utility.fontReset}
                onClick={() => setFontSize('md')}
              >
                A
              </button>
              <button
                type="button"
                className={`font-btn ${fontSize === 'lg' ? 'active' : ''}`}
                aria-label={t.utility.fontIncrease}
                onClick={() => setFontSize('lg')}
              >
                A+
              </button>
            </div>
          </div>
        </div>
      </div>

      <header className="portal-banner">
        <div className="portal-banner-inner">
          <button
            type="button"
            className="portal-brand"
            onClick={() => setActiveView('dashboard')}
            aria-label="CivicAI home"
          >
            <span className="portal-emblem" aria-hidden="true">🏛</span>
            <div>
              <span className="portal-telugu-tag">{t.header.teluguTagline}</span>
              <h1>{t.header.brandTitle}</h1>
              <small>{t.header.brandSub}</small>
            </div>
          </button>
          <div className="portal-motto">
            <strong>{t.header.mottoTe}</strong>
            <span>{t.header.mottoEn}</span>
          </div>
        </div>
      </header>

      <div className="portal-nav-wrap">
        <div className="portal-nav-inner">
          <nav className="portal-nav-links" aria-label="Main navigation">
            <button type="button" className={`portal-nav-btn ${activeView === 'dashboard' ? 'active' : ''}`} onClick={() => setActiveView('dashboard')}>{t.nav.home}</button>
            <button type="button" className={`portal-nav-btn ${activeView === 'schemes' ? 'active' : ''}`} onClick={() => openSchemesWith('', '')}>{t.nav.allSchemes}</button>
            <button type="button" className={`portal-nav-btn ${activeView === 'suggestions' ? 'active' : ''}`} onClick={() => setActiveView('suggestions')}>{t.nav.suggestions}</button>
            <button type="button" className={`portal-nav-btn ${activeView === 'services' ? 'active' : ''}`} onClick={() => setActiveView('services')}>{t.nav.services}</button>
            <button type="button" className={`portal-nav-btn ${activeView === 'complaints' ? 'active' : ''}`} onClick={() => setActiveView('complaints')}>{t.nav.complaints}</button>
            <button type="button" className={`portal-nav-btn ${activeView === 'assistant' ? 'active' : ''}`} onClick={() => openAssistantPrompt('')}>{t.nav.assistant}</button>
          </nav>
          <div className="portal-nav-right">
            <form className="nav-search" onSubmit={handleNavSearch}>
              <Icon name="search" size={16} />
              <input
                value={navSearchInput}
                onChange={event => setNavSearchInput(event.target.value)}
                placeholder={t.nav.searchPlaceholder}
                aria-label={t.nav.searchPlaceholder}
              />
              <button type="submit" className="gold-button">{t.nav.searchBtn}</button>
            </form>
            <button
              type="button"
              className="icon-button"
              aria-label={t.nav.notifications}
              onClick={() => token ? setActiveView('notifications') : setAuthMode('login')}
            >
              <Icon name="bell" size={18} />
            </button>
            {user ? (
              <div className="profile">
                <div className="avatar">{userInitials}</div>
                <div><strong>{user.name}</strong><small>{user.role}</small></div>
                <button type="button" onClick={logout} className="logout-button">{t.nav.logout}</button>
              </div>
            ) : (
              <button type="button" className="login-pill" onClick={() => setAuthMode('login')}>
                <Icon name="user" size={16} /> {t.nav.login}
              </button>
            )}
          </div>
        </div>
      </div>

      {(token || activeView === 'intelligence') && (
        <div className="portal-subnav">
          <div className="portal-subnav-inner">
            {token && user && (
              <button type="button" className={`subnav-chip ${activeView === 'applications' ? 'active' : ''}`} onClick={() => setActiveView('applications')}>
                {user.role === 'officer' ? 'Scheme reviews' : user.role === 'admin' ? 'Scheme monitor' : t.nav.applications}
              </button>
            )}
            {token && user && (
              <button type="button" className={`subnav-chip ${activeView === 'service-requests' ? 'active' : ''}`} onClick={() => setActiveView('service-requests')}>
                {user.role === 'officer' ? 'Assigned service requests' : user.role === 'admin' ? 'Service request monitor' : t.nav.serviceRequests}
              </button>
            )}
            <button type="button" className={`subnav-chip ${activeView === 'intelligence' ? 'active' : ''}`} onClick={() => setActiveView('intelligence')}>
              {t.nav.intelligence}
            </button>
            {user && ['officer', 'admin'].includes(user.role) && (
              <button type="button" className={`subnav-chip ${activeView === 'analytics' ? 'active' : ''}`} onClick={() => setActiveView('analytics')}>
                {t.nav.analytics}
              </button>
            )}
            {user?.role === 'admin' && (
              <button type="button" className={`subnav-chip ${activeView === 'government-intelligence' ? 'active' : ''}`} onClick={() => setActiveView('government-intelligence')}>
                {t.nav.govIntelligence}
              </button>
            )}
            {token && (
              <button type="button" className={`subnav-chip ${activeView === 'notifications' ? 'active' : ''}`} onClick={() => setActiveView('notifications')}>
                {t.nav.notifications}
              </button>
            )}
          </div>
        </div>
      )}

      <main id="main-content" className="portal-main">
        {activeView === 'dashboard' && (
          <Dashboard
            token={token}
            user={user}
            lang={lang}
            t={t}
            toast={setToast}
            setView={setActiveView}
            setAuthMode={setAuthMode}
            onSelectCategory={cat => openSchemesWith(cat, '')}
            onOpenAssistantPrompt={openAssistantPrompt}
          />
        )}
        {activeView === 'schemes' && (
          <Schemes
            key={`${schemeCategory}::${schemeQuery}`}
            token={token}
            user={user}
            lang={lang}
            t={t}
            initialQuery={schemeQuery}
            initialCategory={schemeCategory}
            setAuthMode={setAuthMode}
            setView={setActiveView}
            toast={setToast}
          />
        )}
        {activeView === 'suggestions' && (
          <EligibilityMatcher
            token={token}
            lang={lang}
            t={t}
            setAuthMode={setAuthMode}
            setView={setActiveView}
            toast={setToast}
          />
        )}
        {activeView === 'complaints' && <Complaints token={token} user={user} lang={lang} t={t} setAuthMode={setAuthMode} toast={setToast} />}
        {activeView === 'services' && <ServiceDirectory token={token} user={user} setAuthMode={setAuthMode} toast={setToast} onStartRequest={service => { setServiceRequestServiceId(service.id); setActiveView('service-requests') }} />}
        {activeView === 'applications' && <SchemeApplications token={token} user={user} setAuthMode={setAuthMode} toast={setToast} />}
        {activeView === 'service-requests' && <ServiceRequests token={token} user={user} setAuthMode={setAuthMode} toast={setToast} initialServiceId={serviceRequestServiceId} />}
        {activeView === 'intelligence' && <ComplaintIntelligence token={token} setAuthMode={setAuthMode} />}
        {activeView === 'assistant' && <CitizenAssistant key={assistantSessionKey} token={token} lang={lang} setAuthMode={setAuthMode} initialPrompt={assistantInitialPrompt} />}
        {activeView === 'analytics' && <AnalyticsDashboard token={token} setAuthMode={setAuthMode} />}
        {activeView === 'government-intelligence' && <GovernmentIntelligence token={token} user={user} setAuthMode={setAuthMode} />}
        {activeView === 'notifications' && <NotificationsView token={token} setAuthMode={setAuthMode} />}
      </main>

      <footer className="portal-footer">
        <div className="portal-footer-inner">
          <strong>{t.footer.note}</strong>
          <span>{t.footer.disclaimer}</span>
        </div>
      </footer>

      {authMode && <AuthModal mode={authMode} t={t} setMode={setAuthMode} onClose={() => setAuthMode(null)} onLogin={login} toast={setToast} />}
      {toast && <div className="toast">{toast}</div>}
    </div>
  )
}

function Dashboard({ token, user, lang, t, toast, setView, setAuthMode, onSelectCategory, onOpenAssistantPrompt }) {
  const [liveSchemes, setLiveSchemes] = useState([])
  const [selectedSpotlight, setSelectedSpotlight] = useState(null)

  useEffect(() => {
    let cancelled = false
    api
      .get('/schemes/', { params: { limit: 100 } })
      .then(res => {
        if (!cancelled && Array.isArray(res.data)) setLiveSchemes(res.data)
      })
      .catch(() => {})
    return () => {
      cancelled = true
    }
  }, [])

  const catalog = liveSchemes.length > 0 ? liveSchemes : FALLBACK_SCHEMES_CATALOG
  const flagship = catalog[0]
  const flagshipInfo = getSchemeLocalized(flagship, lang)

  const categoryCounts = SCHEME_CATEGORIES.reduce((acc, cat) => {
    const liveMatches = liveSchemes.filter(
      s => String(s.category || '').toLowerCase() === cat.id.toLowerCase(),
    ).length
    acc[cat.id] = liveSchemes.length > 0 ? liveMatches || cat.badgeCount : cat.badgeCount
    return acc
  }, {})

  return (
    <div className="content dashboard">
      <section className="home-hero-band">
        <div>
          <span className="hero-kicker">— {t.hero.kicker}</span>
          <h2>
            {t.hero.titlePrefix}
            <span>{t.hero.titleHighlight}</span>
          </h2>
          <p className="hero-sub-te">{t.hero.subTe}</p>
          <p className="hero-desc">{t.hero.description}</p>
          <div className="hero-cta-row">
            <button type="button" className="gold-button" onClick={() => setView('suggestions')}>
              {t.hero.ctaEligibility} →
            </button>
            <button type="button" className="hero-outline-btn" onClick={() => setView('services')}>
              {t.hero.ctaBrowse}
            </button>
            <button type="button" className="hero-outline-btn" onClick={() => setView('complaints')}>
              {t.hero.ctaGrievance}
            </button>
          </div>
        </div>
        <div className="meeseva-desk-card">
          <h3>{t.hero.quickPanelTitle}</h3>
          <p>{t.hero.quickPanelSub}</p>
          <div className="meeseva-desk-actions">
            <button type="button" className="desk-tile-btn" onClick={() => onSelectCategory('')}>
              <span>📋</span><span>{t.nav.allSchemes}</span>
            </button>
            <button type="button" className="desk-tile-btn" onClick={() => setView('services')}>
              <span>🏛️</span><span>{t.nav.services}</span>
            </button>
            <button type="button" className="desk-tile-btn" onClick={() => user ? setView('applications') : setAuthMode('login')}>
              <span>📄</span><span>{t.nav.applications}</span>
            </button>
            <button type="button" className="desk-tile-btn" onClick={() => onOpenAssistantPrompt('')}>
              <span>💬</span><span>{t.nav.assistant}</span>
            </button>
          </div>
          <div className="hero-stats-grid">
            <div className="hero-stat-box">
              <strong>{liveSchemes.length > 0 ? liveSchemes.length : '16+'}</strong>
              <span>{t.hero.statSchemes}</span>
            </div>
            <div className="hero-stat-box">
              <strong>{SCHEME_CATEGORIES.length}</strong>
              <span>{t.hero.statCategories}</span>
            </div>
            <div className="hero-stat-box">
              <strong>EN / తె</strong>
              <span>{t.hero.statLanguages}</span>
            </div>
          </div>
        </div>
      </section>

      <div className="portal-section-title">
        <div>
          <h2>{t.stepsGuide.title}</h2>
          <p>{t.stepsGuide.subtitle}</p>
        </div>
      </div>
      <section className="steps-guide-grid">
        {t.stepsGuide.steps.map(step => (
          <article key={step.num} className="step-guide-card">
            <span className="step-guide-num">{step.num}</span>
            <h4>{step.title}</h4>
            <p>{step.desc}</p>
          </article>
        ))}
      </section>

      <div className="quick-tags-bar">
        <span>{t.categoriesSection.quickFilterLabel}</span>
        {QUICK_CATEGORY_TAGS.map(tag => (
          <button
            key={tag.labelEn}
            type="button"
            className="tag-chip"
            onClick={() => onSelectCategory(tag.category)}
          >
            {lang === 'te' ? tag.labelTe : tag.labelEn}
          </button>
        ))}
      </div>

      <section className="flagship-card">
        <div>
          <span className="flagship-badge">★ {t.flagship.badge}</span>
          <h3>{flagshipInfo.title}</h3>
          <p>{flagshipInfo.description}</p>
          <div className="flagship-pills">
            <span>{flagshipInfo.categoryLabel}</span>
            <span>{lang === 'te' ? 'రాష్ట్ర పథకం' : 'State Scheme'}</span>
            <span>{t.flagship.open}</span>
          </div>
          <button type="button" className="gold-button" onClick={() => setSelectedSpotlight(flagship)}>
            {t.flagship.viewDetails} →
          </button>
        </div>
        <div className="flagship-facts">
          <div className="flagship-fact-row">
            <span>{t.flagship.benefitLabel}</span>
            <strong>{flagshipInfo.benefit || '₹13,500'}</strong>
          </div>
          <div className="flagship-fact-row">
            <span>{t.flagship.beneficiariesLabel}</span>
            <strong>{flagshipInfo.beneficiaries || '51L+'}</strong>
          </div>
          <div className="flagship-fact-row">
            <span>{t.flagship.ministryLabel}</span>
            <strong>{flagshipInfo.ministry || 'Agri & Farmers Welfare'}</strong>
          </div>
          <div className="flagship-fact-row">
            <span>{t.flagship.statusLabel}</span>
            <strong className="status-open">● {t.flagship.open}</strong>
          </div>
        </div>
      </section>

      <div className="portal-section-title">
        <div>
          <h2>{t.categoriesSection.title}</h2>
          <p>{t.categoriesSection.subtitle}</p>
        </div>
        <button type="button" className="text-button" onClick={() => onSelectCategory('')}>
          {t.categoriesSection.allCategories} →
        </button>
      </div>

      <section className="category-grid">
        {SCHEME_CATEGORIES.map(category => (
          <button
            key={category.id}
            type="button"
            className="category-tile"
            onClick={() => onSelectCategory(category.id)}
          >
            <span className="category-tile-icon" aria-hidden="true">{category.icon}</span>
            <strong>{lang === 'te' ? category.labelTe : category.labelEn}</strong>
            <small>{lang === 'te' ? category.labelEn : category.labelTe}</small>
            <span>{categoryCounts[category.id]} {t.categoriesSection.schemesUnit}</span>
          </button>
        ))}
      </section>

      <div className="portal-section-title">
        <div>
          <h2>{t.notices.title}</h2>
          <p>{t.notices.subtitle}</p>
        </div>
      </div>

      <section className="split-portal-grid">
        <article className="portal-panel-card">
          <div className="portal-panel-head">
            <span>📋 {t.notices.latestTitle}</span>
            {user && (
              <button type="button" className="lang-pill" onClick={() => setView('notifications')}>
                {t.notices.viewAllNotifications}
              </button>
            )}
          </div>
          <div className="notice-list">
            {NOTICE_UPDATES.map(item => (
              <button
                key={item.id}
                type="button"
                className="notice-item"
                onClick={() => onSelectCategory(item.category)}
              >
                <span className={`notice-dot ${item.dot}`} />
                <div>
                  <strong>
                    {lang === 'te' ? item.titleTe : item.titleEn}
                    {item.isNew && <span className="new-pill">{t.notices.newTag}</span>}
                  </strong>
                  <small>{lang === 'te' ? item.dateTe : item.dateEn}</small>
                </div>
              </button>
            ))}
          </div>
        </article>

        <article className="portal-panel-card">
          <div className="portal-panel-head">
            <span>💬 {t.notices.aiTitle}</span>
          </div>
          <div className="assistant-spotlight-body">
            <p>{t.notices.aiDescription}</p>
            <div className="prompt-box">
              <span>{t.notices.tryAsking}</span>
              {t.notices.prompts.map(prompt => (
                <button
                  key={prompt}
                  type="button"
                  className="prompt-pill"
                  onClick={() => onOpenAssistantPrompt(prompt)}
                >
                  “{prompt}”
                </button>
              ))}
            </div>
            <button type="button" className="gold-button" style={{ justifyContent: 'center', padding: '12px 18px' }} onClick={() => onOpenAssistantPrompt('')}>
              {t.notices.openAssistant} →
            </button>
          </div>
        </article>
      </section>

      <div className="portal-section-title">
        <div>
          <h2>{t.quickServices.title}</h2>
          <p>{t.quickServices.subtitle}</p>
        </div>
      </div>

      <section className="action-grid">
        <ActionCard icon="file" title={t.quickServices.reportComplaintTitle} text={t.quickServices.reportComplaintDesc} onClick={() => user ? setView('complaints') : setAuthMode('login')} />
        <ActionCard icon="grid" title={t.quickServices.servicesTitle} text={t.quickServices.servicesDesc} onClick={() => user ? setView('services') : setAuthMode('login')} />
        <ActionCard icon="file" title={t.quickServices.applicationsTitle} text={t.quickServices.applicationsDesc} onClick={() => user ? setView('applications') : setAuthMode('login')} />
        <ActionCard icon="spark" title={t.quickServices.aiComplaintTitle} text={t.quickServices.aiComplaintDesc} onClick={() => setView('intelligence')} />
      </section>

      {selectedSpotlight && (
        <SchemeModal
          scheme={selectedSpotlight}
          token={token}
          lang={lang}
          t={t}
          setAuthMode={setAuthMode}
          setView={setView}
          toast={toast}
          onClose={() => setSelectedSpotlight(null)}
        />
      )}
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

function AuthModal({ mode, t, setMode, onClose, onLogin, toast }) {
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
      const validationMessage = Array.isArray(detail) ? detail[0]?.msg : null
      setError(
        typeof detail === 'string'
          ? detail
          : typeof validationMessage === 'string'
            ? validationMessage
            : !err.response
              ? 'Unable to reach the server. Please try again when the service is available.'
              : 'Please check your details and try again.',
      )
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="modal-backdrop" onMouseDown={(event) => event.target === event.currentTarget && onClose()}>
      <form className="auth-modal" onSubmit={submit}>
        <button type="button" className="modal-close" onClick={onClose}>×</button>
        <div className="auth-logo"><span>C</span></div>
        <h2>{mode === 'register' ? t.auth.registerTitle : t.auth.signInTitle}</h2>
        <p>{mode === 'register' ? t.auth.registerSub : t.auth.signInSub}</p>
        {mode === 'register' && <label>{t.auth.fullName}<input name="name" value={form.name} onChange={update} minLength="2" required /></label>}
        <label>{t.auth.email}<input name="email" type="email" value={form.email} onChange={update} required /></label>
        <label>{t.auth.password}<input name="password" type="password" value={form.password} onChange={update} minLength={mode === 'register' ? 8 : 1} required /></label>
        {error && <div className="form-error">{error}</div>}
        <button className="primary-button auth-submit" disabled={loading}>{loading ? 'Please wait…' : mode === 'register' ? t.auth.registerBtn : t.auth.signInBtn}</button>
        <button type="button" className="text-button" onClick={() => setMode(mode === 'login' ? 'register' : 'login')}>
          {mode === 'login' ? t.auth.switchToRegister : t.auth.switchToLogin}
        </button>
      </form>
    </div>
  )
}

function Complaints({ token, user, t, setAuthMode, toast }) {
  const [complaints, setComplaints] = useState([])
  const [loading, setLoading] = useState(false)
  const [loadError, setLoadError] = useState('')
  const [showForm, setShowForm] = useState(false)
  const [form, setForm] = useState({ title: '', description: '' })
  const [tracking, setTracking] = useState('')

  const loadComplaints = useCallback(async () => {
    setLoading(true)
    setLoadError('')
    try {
      const response = await api.get('/complaints/')
      setComplaints(response.data)
    } catch (err) {
      if (err.response?.status === 401) {
        setLoadError('Please sign in again to view your complaints.')
      } else {
        setLoadError('Unable to load complaints. Please try again.')
      }
    } finally {
      setLoading(false)
    }
  }, [])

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
      if (err.response?.status !== 401) {
        toast(err.response?.data?.detail?.[0]?.msg || err.response?.data?.detail || 'Could not submit complaint.')
      }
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
    return <div className="content empty-state"><span className="empty-icon"><Icon name="file" size={28} /></span><h2>{t.complaints.signInHeading}</h2><p>{t.complaints.signInBody}</p><button className="primary-button" onClick={() => setAuthMode('login')}>{t.complaints.signInBtn}</button></div>
  }

  return (
    <div className="content">
      {token ? (
        <div className="complaint-toolbar">
          <form className="search-track" onSubmit={trackComplaint}>
            <Icon name="search" size={18} />
            <input value={tracking} onChange={event => setTracking(event.target.value)} placeholder={t.complaints.trackPlaceholder} />
            <button type="submit">{t.complaints.trackBtn}</button>
          </form>
          <button className="primary-button" onClick={() => setShowForm(!showForm)}><Icon name="plus" size={18} /> {t.complaints.newComplaint}</button>
        </div>
      ) : null}

      {showForm && (
        <form className="complaint-form" onSubmit={submit}>
          <div className="form-heading"><div><span className="card-kicker">New report</span><h2>Describe the civic issue</h2></div><button type="button" className="modal-close static" onClick={() => setShowForm(false)}>×</button></div>
          <label>Title<input value={form.title} onChange={event => setForm({ ...form, title: event.target.value })} minLength="5" maxLength="200" placeholder="e.g. Water leakage near market road" required /></label>
          <label>Description<textarea value={form.description} onChange={event => setForm({ ...form, description: event.target.value })} minLength="10" maxLength="10000" placeholder="Describe the location, issue, and urgency…" required /></label>
          <div className="form-actions"><button type="button" className="secondary-button" onClick={() => setShowForm(false)}>Cancel</button><button className="primary-button">Submit complaint</button></div>
        </form>
      )}

      <section className="complaints-section">
        <div className="section-heading"><div><span className="card-kicker">{t.complaints.recentKicker}</span><h2>{t.complaints.yourComplaints}</h2></div><button className="text-button" onClick={loadComplaints}>{t.complaints.refresh}</button></div>
        {loading ? <div className="loading">Loading complaints…</div> : loadError ? <div className="empty-inline"><p>{loadError}</p></div> : complaints.length === 0 ? <div className="empty-inline"><Icon name="file" size={24} /><p>No complaints found.</p></div> :
          <div className="complaint-list">{complaints.map(item => <ComplaintCard key={item.id} item={item} user={user} onStatusChange={updateStatus} />)}</div>}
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

function GovernmentIntelligence({ token, user, setAuthMode }) {
  function defaultFilters() {
    const toInputDate = date => [
      date.getFullYear(),
      String(date.getMonth() + 1).padStart(2, '0'),
      String(date.getDate()).padStart(2, '0'),
    ].join('-')
    const end = new Date()
    const start = new Date(end)
    start.setDate(start.getDate() - 89)
    return {
      date_from: toInputDate(start),
      date_to: toInputDate(end),
      department_id: '',
      status: '',
      granularity: 'monthly',
    }
  }
  const [filters, setFilters] = useState(defaultFilters)
  const [appliedFilters, setAppliedFilters] = useState(() => filters)
  const [data, setData] = useState(null)
  const [departments, setDepartments] = useState([])
  const [loading, setLoading] = useState(false)
  const [exporting, setExporting] = useState(false)
  const [error, setError] = useState('')
  const requestSequence = useRef(0)

  const loadIntelligence = useCallback(async () => {
    if (!token || user?.role !== 'admin') return
    const sequence = ++requestSequence.current
    setLoading(true)
    setError('')
    const params = Object.fromEntries(
      Object.entries(appliedFilters).filter(([, value]) => value !== '')
    )
    try {
      const insightsRequest = api.get('/admin/intelligence/ai-insights', { params }).then(
        response => ({ data: response.data }),
        requestError => ({ error: requestError })
      )
      const [overview, complaints, schemes, requests, departmentStats, trends] = await Promise.all([
        api.get('/admin/intelligence/overview', { params }),
        api.get('/admin/intelligence/complaints', { params }),
        api.get('/admin/intelligence/schemes', { params }),
        api.get('/admin/intelligence/service-requests', { params }),
        api.get('/admin/intelligence/departments', { params: { ...params, limit: 100 } }),
        api.get('/admin/intelligence/trends', { params }),
      ])
      if (sequence !== requestSequence.current) return
      setData({
        overview: overview.data,
        complaints: complaints.data,
        schemes: schemes.data,
        requests: requests.data,
        departmentStats: departmentStats.data,
        trends: trends.data,
        insights: null,
      })
      setDepartments(current => current.length ? current : departmentStats.data.departments)
      insightsRequest.then(result => {
        if (sequence !== requestSequence.current) return
        if (result.error) {
          setError('Unable to load advisory insights.')
          return
        }
        setData(current => current ? { ...current, insights: result.data } : current)
      })
    } catch (requestError) {
      if (sequence !== requestSequence.current) return
      const detail = requestError.response?.data?.detail
      setError(typeof detail === 'string' ? detail : 'Unable to load government intelligence.')
    } finally {
      if (sequence === requestSequence.current) setLoading(false)
    }
  }, [appliedFilters, token, user?.role])

  useEffect(() => {
    const timer = setTimeout(loadIntelligence, 0)
    return () => clearTimeout(timer)
  }, [loadIntelligence])

  function updateFilter(event) {
    setFilters(current => ({ ...current, [event.target.name]: event.target.value }))
  }

  async function exportReport() {
    setExporting(true)
    setError('')
    const params = Object.fromEntries(
      Object.entries(appliedFilters).filter(([, value]) => value !== '')
    )
    try {
      const response = await api.get('/admin/intelligence/reports', {
        params,
        responseType: 'blob',
      })
      const url = URL.createObjectURL(response.data)
      const link = document.createElement('a')
      link.href = url
      link.download = 'civicai-government-intelligence.csv'
      document.body.appendChild(link)
      link.click()
      link.remove()
      setTimeout(() => URL.revokeObjectURL(url), 0)
    } catch (requestError) {
      const detail = requestError.response?.data?.detail
      setError(typeof detail === 'string' ? detail : 'Unable to export the report.')
    } finally {
      setExporting(false)
    }
  }

  if (!token || user?.role !== 'admin') {
    return <div className="content empty-state"><span className="empty-icon"><Icon name="chart" size={28} /></span><h2>Administrator access required</h2><p>Sign in with an administrator account to view cross-department statistics.</p><button className="primary-button" onClick={() => setAuthMode('login')}>Sign in</button></div>
  }

  return (
    <div className="content analytics-content government-intelligence-content">
      <section className="analytics-toolbar">
        <div><span className="card-kicker">Aggregated operations</span><h2>Government intelligence</h2></div>
        <div className="intelligence-toolbar-actions">
          <button className="secondary-button" onClick={exportReport} disabled={exporting || loading}>{exporting ? 'Exporting…' : 'Export CSV'}</button>
          <button className="secondary-button" onClick={loadIntelligence} disabled={loading}>{loading ? 'Refreshing…' : 'Refresh'}</button>
        </div>
      </section>

      <form className="analytics-filters intelligence-filters" onSubmit={event => { event.preventDefault(); setAppliedFilters(filters) }}>
        <label>From<input type="date" name="date_from" value={filters.date_from} onChange={updateFilter} /></label>
        <label>To<input type="date" name="date_to" value={filters.date_to} onChange={updateFilter} /></label>
        <label>Department<select name="department_id" value={filters.department_id} onChange={updateFilter}><option value="">All departments</option>{departments.map(item => <option key={item.department_id} value={item.department_id}>{item.department_name}</option>)}</select></label>
        <label>Status<select name="status" value={filters.status} onChange={updateFilter}><option value="">All statuses</option><option value="pending">Complaint pending</option><option value="under_review">Complaint under review</option><option value="in_progress">Complaint in progress</option><option value="resolved">Complaint resolved</option><option value="rejected">Complaint rejected</option><option value="SUBMITTED">Submitted</option><option value="UNDER_REVIEW">Under review</option><option value="ADDITIONAL_INFORMATION_REQUIRED">Additional information required</option><option value="RESUBMITTED">Resubmitted</option><option value="IN_PROGRESS">In progress</option><option value="COMPLETED">Completed</option><option value="APPROVED">Approved</option><option value="REJECTED">Rejected</option><option value="closed">Complaint closed</option></select></label>
        <label>Trend<select name="granularity" value={filters.granularity} onChange={updateFilter}><option value="monthly">Monthly</option><option value="daily">Daily</option></select></label>
        <button className="primary-button intelligence-apply">Apply filters</button>
      </form>
      <p className="intelligence-date-note">Date filters are inclusive UTC calendar dates. Service and scheme trends use submission dates.</p>

      {error && <div className="classification-error" role="alert">{error}</div>}
      {loading && !data ? <div className="loading">Loading aggregated intelligence…</div> : data && (
        <>
          <section className="analytics-summary intelligence-summary">
            <MetricCard label="Complaints" value={data.overview.complaints} />
            <MetricCard label="Scheme applications" value={data.overview.scheme_applications} />
            <MetricCard label="Service requests" value={data.overview.service_requests} />
            <MetricCard label="Pending workloads" value={data.overview.pending_workload} />
            <MetricCard label="Overdue requests" value={data.requests.overdue} accent />
            <MetricCard label={`Avg. processing days (${data.requests.processing_samples})`} value={data.requests.average_processing_days ?? '—'} />
          </section>

          <section className="analytics-insights">
            <div className="section-heading"><div><span className="card-kicker">AI advisory</span><h2>Operational insights</h2></div></div>
            <p className="intelligence-advisory">AI prioritizes only server-verified aggregate facts. Displayed wording and metrics are generated from CivicAI data; no personal records are sent to Gemini. These highlights do not make official decisions.</p>
            <div className="insight-grid">{!data.insights ? <div className="empty-inline"><p>Preparing advisory highlights…</p></div> : data.insights.insights.length ? data.insights.insights.map((insight, index) => <article className="insight-card" key={insight.id}><span>{String(index + 1).padStart(2, '0')}</span><div><strong>{insight.title}</strong><p>{insight.detail}</p></div></article>) : <div className="empty-inline"><p>No aggregate insights are available for this filter.</p></div>}</div>
            {data.insights && <small className="intelligence-source">{data.insights.generated_by === 'gemini_priority' ? 'AI-prioritized' : 'Deterministic fallback'} · Advisory statistics only</small>}
          </section>

          <section className="analytics-grid">
            <ChartCard title="Frequently reported complaint categories" items={data.complaints.categories} max={Math.max(1, ...data.complaints.categories.map(item => item.count))} />
            <ChartCard title="Complaint distribution by department" items={data.complaints.departments} max={Math.max(1, ...data.complaints.departments.map(item => item.count))} />
            <ChartCard title="Complaint status breakdown" items={data.complaints.statuses} max={Math.max(1, ...data.complaints.statuses.map(item => item.count))} />
            <ChartCard title="Scheme applications by scheme" items={data.schemes.by_scheme} max={Math.max(1, ...data.schemes.by_scheme.map(item => item.count))} />
            <ChartCard title="Scheme application status" items={data.schemes.statuses} max={Math.max(1, ...data.schemes.statuses.map(item => item.count))} />
            <ChartCard title="Service requests by department" items={data.requests.by_department} max={Math.max(1, ...data.requests.by_department.map(item => item.count))} />
            <ChartCard title="Service requests by service" items={data.requests.by_service} max={Math.max(1, ...data.requests.by_service.map(item => item.count))} />
            <ChartCard title="Service request status" items={data.requests.statuses} max={Math.max(1, ...data.requests.statuses.map(item => item.count))} />
            <ChartCard title="Document verification status" items={data.schemes.document_statuses} max={Math.max(1, ...data.schemes.document_statuses.map(item => item.count))} />
          </section>

          <section className="trend-card">
            <div className="section-heading"><div><span className="card-kicker">{appliedFilters.granularity} intervals</span><h2>Service volume trends</h2></div></div>
            <TrendSeries title="Complaints" items={data.trends.complaints} />
            <TrendSeries title="Scheme applications" items={data.trends.scheme_applications} />
            <TrendSeries title="Service requests" items={data.trends.service_requests} />
          </section>

          <section className="trend-card">
            <div className="section-heading"><div><span className="card-kicker">Department performance</span><h2>Workload and completion</h2></div></div>
            {data.departmentStats.departments.length === 0 ? <div className="empty-inline"><p>No department metrics match the selected filters.</p></div> : (
              <div className="intelligence-table-wrap"><table className="intelligence-table"><thead><tr><th>Department</th><th>Total workload</th><th>Complaints</th><th>Applications</th><th>Requests</th><th>Pending</th><th>Completed</th><th>Overdue</th><th>Completion</th><th>Avg. days</th></tr></thead><tbody>{data.departmentStats.departments.map(item => <tr key={item.department_id}><th>{item.department_name}</th><td>{item.total_workload}</td><td>{item.complaints}</td><td>{item.scheme_applications}</td><td>{item.service_requests}</td><td>{item.pending_requests}</td><td>{item.completed_requests}</td><td>{item.overdue_requests}</td><td>{item.completion_rate}%</td><td>{item.average_processing_days ?? '—'}</td></tr>)}</tbody></table></div>
            )}
          </section>

          <section className="trend-card">
            <div className="section-heading"><div><span className="card-kicker">{appliedFilters.granularity} intervals</span><h2>Department request performance trends</h2></div></div>
            {data.departmentStats.performance_trends.length === 0 ? <div className="empty-inline"><p>No matching department trends.</p></div> : (
              <div className="intelligence-table-wrap"><table className="intelligence-table"><thead><tr><th>Period</th><th>Department</th><th>Submitted</th><th>Completed</th></tr></thead><tbody>{data.departmentStats.performance_trends.map((item, index) => <tr key={`${item.period}-${item.department_id}-${index}`}><th>{item.period}</th><td>{item.department_name}</td><td>{item.submitted}</td><td>{item.completed}</td></tr>)}</tbody></table></div>
            )}
          </section>

          <section className="trend-card">
            <div className="section-heading"><div><span className="card-kicker">Assigned operations</span><h2>Officer workload</h2></div></div>
            {data.departmentStats.officer_workloads.length === 0 ? <div className="empty-inline"><p>No assigned officer workloads match the selected filters.</p></div> : (
              <div className="intelligence-table-wrap"><table className="intelligence-table"><thead><tr><th>Officer</th><th>Department</th><th>Complaints</th><th>Applications</th><th>Requests</th><th>Total</th></tr></thead><tbody>{data.departmentStats.officer_workloads.map((item, index) => <tr key={`${item.officer_name}-${index}`}><th>{item.officer_name}</th><td>{item.department_name}</td><td>{item.assigned_complaints}</td><td>{item.scheme_applications}</td><td>{item.service_requests}</td><td>{item.total_workload}</td></tr>)}</tbody></table></div>
            )}
          </section>
        </>
      )}
    </div>
  )
}

function TrendSeries({ title, items }) {
  const max = Math.max(1, ...items.map(item => item.count))
  return (
    <div className="trend-series">
      <strong>{title}</strong>
      {items.length === 0 ? <span className="chart-empty">No matching trends.</span> : <div className="trend-bars">{items.map(item => <div className="trend-column" key={item.period}><div className="trend-value">{item.count}</div><div className="trend-bar" style={{ height: `${Math.max(8, (item.count / max) * 90)}px` }}></div><span>{item.period}</span></div>)}</div>}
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

function CitizenAssistant({ token, lang = 'en', setAuthMode, initialPrompt = '' }) {
  const [question, setQuestion] = useState(initialPrompt)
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
    return (
      <div className="content empty-state">
        <span className="empty-icon"><Icon name="spark" size={28} /></span>
        <h2>{lang === 'te' ? 'AI సహాయకుడిని ఉపయోగించడానికి లాగిన్ అవ్వండి' : 'Sign in to use the citizen assistant'}</h2>
        <p>{lang === 'te' ? 'ప్రభుత్వ పథకాలు మరియు CivicAI సేవలపై తక్షణ సమాచారం పొందండి.' : 'The assistant can help with public scheme information and CivicAI service guidance.'}</p>
        <button className="primary-button" onClick={() => setAuthMode('login')}>{lang === 'te' ? 'లాగిన్' : 'Sign in'}</button>
      </div>
    )
  }

  return (
    <div className="content assistant-content">
      <section className="intelligence-notice">
        <span className="action-icon"><Icon name="spark" size={22} /></span>
        <div>
          <strong>{lang === 'te' ? 'ధృవీకరించిన సమాచారం మాత్రమే' : 'Approved information only'}</strong>
          <p>{lang === 'te' ? 'ఈ సహాయకుడు CivicAI పథకాల రికార్డుల ఆధారంగా మాత్రమే మార్గదర్శనం ఇస్తుంది. వ్యక్తిగత వివరాలు లేదా ట్రాకింగ్ నంబర్లు నమోదు చేయకండి.' : 'Answers use active CivicAI scheme records and service guidance. Do not enter personal information, complaint descriptions, or tracking numbers. Conversations are not saved.'}</p>
        </div>
      </section>
      <section className="assistant-panel" aria-label="Citizen assistant">
        <div className="section-heading">
          <div>
            <span className="card-kicker">{lang === 'te' ? 'CivicAI మార్గదర్శి' : 'CivicAI guide'}</span>
            <h2>{lang === 'te' ? 'నేను మీకు ఎలా సహాయపడగలను?' : 'How can I help?'}</h2>
          </div>
          <button className="text-button" onClick={() => { setMessages([]); setError('') }} disabled={loading}>
            {lang === 'te' ? 'కొత్త చాట్' : 'New chat'}
          </button>
        </div>
        <div className="assistant-messages" aria-live="polite">
          {messages.length === 0 && (
            <p className="assistant-empty">
              {lang === 'te'
                ? 'ప్రభుత్వ పథకాలు, దరఖాస్తు విధానం, ఫిర్యాదుల నమోదు లేదా శాఖ కేటాయింపు గురించి అడగండి.'
                : 'Ask about listed schemes, application instructions, complaint registration or tracking, or department assignment.'}
            </p>
          )}
          {messages.map((message, index) => (
            <article className={`assistant-message ${message.role}`} key={`${index}-${message.role}`}>
              <p>{message.text || message.answer}</p>
              {message.sources?.length > 0 && <ul className="assistant-sources">{message.sources.map(source => <li key={`${source.title}-${source.url || ''}`}>{source.url ? <a href={source.url} target="_blank" rel="noreferrer">{source.title} (official source)</a> : source.title}</li>)}</ul>}
              {message.disclaimer && <small>{message.disclaimer}</small>}
            </article>
          ))}
          {loading && <p className="loading" role="status">{lang === 'te' ? 'సమాచారం వెతుకుతోంది…' : 'Finding approved information…'}</p>}
        </div>
        {error && <div className="classification-error" role="alert">{error}</div>}
        <form className="assistant-form" onSubmit={ask}>
          <label htmlFor="assistant-question">{lang === 'te' ? 'మీ ప్రశ్న' : 'Your question'}</label>
          <textarea
            id="assistant-question"
            value={question}
            onChange={event => setQuestion(event.target.value)}
            maxLength="500"
            rows="3"
            placeholder={lang === 'te' ? 'ఉదా: నాకు ఏ పథకాలు వర్తిస్తాయి?' : 'For example: How do I track a complaint?'}
            required
          />
          <button className="primary-button" type="submit" disabled={loading || question.trim().length < 3}>
            <Icon name="arrow" size={17} />{loading ? (lang === 'te' ? 'ఆలోచిస్తోంది…' : 'Thinking…') : (lang === 'te' ? 'అడగండి' : 'Ask assistant')}
          </button>
        </form>
      </section>
    </div>
  )
}

function ComplaintCard({ item, user, onStatusChange }) {
  const [status, setStatus] = useState(item.status)
  const [history, setHistory] = useState([])
  const [showTimeline, setShowTimeline] = useState(false)
  const [remark, setRemark] = useState('')
  const [resolutionNote, setResolutionNote] = useState('')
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

function ServiceDirectory({ token, user, setAuthMode, toast, onStartRequest }) {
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

      {selected && <ServiceDetailModal service={selected} onClose={() => setSelected(null)} onStartRequest={user?.role === 'citizen' ? () => onStartRequest(selected) : null} />}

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

function ServiceDetailModal({ service, onClose, onStartRequest }) {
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
        {onStartRequest && <button className="secondary-button" type="button" onClick={onStartRequest}>Start a service request</button>}
        <a className="primary-button" href={service.source_url} target="_blank" rel="noopener noreferrer">Open official service source <Icon name="arrow" size={17} /></a>
      </article>
    </div>
  )
}

function toLocalDateTimeInput(value) {
  const date = new Date(value)
  if (Number.isNaN(date.getTime())) return ''
  date.setMinutes(date.getMinutes() - date.getTimezoneOffset())
  return date.toISOString().slice(0, 16)
}

function getServiceRequestStatusOptions(currentStatus) {
  if (currentStatus === 'SUBMITTED') return ['UNDER_REVIEW']
  if (currentStatus === 'UNDER_REVIEW') return ['IN_PROGRESS', 'COMPLETED', 'REJECTED']
  if (currentStatus === 'RESUBMITTED') return ['UNDER_REVIEW', 'IN_PROGRESS']
  if (currentStatus === 'IN_PROGRESS') return ['COMPLETED', 'REJECTED']
  return []
}

function ServiceRequests({ token, user, setAuthMode, toast, initialServiceId }) {
  const isCitizen = user?.role === 'citizen'
  const isOfficer = user?.role === 'officer'
  const isAdmin = user?.role === 'admin'
  const canProcess = isOfficer || isAdmin
  const [requests, setRequests] = useState([])
  const [total, setTotal] = useState(0)
  const [offset, setOffset] = useState(0)
  const [services, setServices] = useState([])
  const [departments, setDepartments] = useState([])
  const [officers, setOfficers] = useState([])
  const [statistics, setStatistics] = useState(null)
  const [filters, setFilters] = useState({
    department_id: '',
    officer_id: '',
    status: '',
    created_from: '',
    created_to: '',
  })
  const [serviceId, setServiceId] = useState(initialServiceId ? String(initialServiceId) : '')
  const [requestDetails, setRequestDetails] = useState('')
  const [selectedId, setSelectedId] = useState(null)
  const [selected, setSelected] = useState(null)
  const [history, setHistory] = useState([])
  const [adminHistory, setAdminHistory] = useState([])
  const [documents, setDocuments] = useState([])
  const [documentType, setDocumentType] = useState('')
  const [documentFile, setDocumentFile] = useState(null)
  const [reviewStatus, setReviewStatus] = useState('')
  const [publicRemark, setPublicRemark] = useState('')
  const [internalRemark, setInternalRemark] = useState('')
  const [informationRequest, setInformationRequest] = useState('')
  const [informationInternalRemark, setInformationInternalRemark] = useState('')
  const [citizenResponse, setCitizenResponse] = useState('')
  const [assignedOfficerId, setAssignedOfficerId] = useState('')
  const [dueAt, setDueAt] = useState('')
  const [loading, setLoading] = useState(false)
  const [detailsLoading, setDetailsLoading] = useState(false)
  const [actionLoading, setActionLoading] = useState(false)
  const [error, setError] = useState('')
  const detailsRequest = useRef(0)

  const loadRequests = useCallback(async () => {
    if (!token || !user) return
    setLoading(true)
    setError('')
    try {
      let endpoint = '/service-requests/'
      let params = { offset, limit: 20 }
      if (isOfficer) endpoint = '/service-requests/officer/assigned'
      if (isAdmin) {
        endpoint = '/service-requests/admin'
        params = { ...params }
        Object.entries(filters).forEach(([key, value]) => {
          if (value) params[key] = value
        })
      }
      const response = await api.get(endpoint, { params })
      setRequests(response.data.items)
      setTotal(response.data.total)
    } catch (requestError) {
      const detail = requestError.response?.data?.detail
      setError(typeof detail === 'string' ? detail : 'Unable to load service requests.')
    } finally {
      setLoading(false)
    }
  }, [filters, isAdmin, isOfficer, offset, token, user])

  const loadAdminData = useCallback(async () => {
    if (!token || !isAdmin) return
    try {
      const [statisticsResponse, officersResponse, departmentsResponse] = await Promise.all([
        api.get('/service-requests/admin/statistics'),
        api.get('/service-requests/admin/officers'),
        api.get('/services/departments/admin'),
      ])
      setStatistics(statisticsResponse.data)
      setOfficers(officersResponse.data)
      setDepartments(departmentsResponse.data)
    } catch (requestError) {
      const detail = requestError.response?.data?.detail
      setError(typeof detail === 'string' ? detail : 'Unable to load service request monitoring data.')
    }
  }, [isAdmin, token])

  const loadServices = useCallback(async () => {
    if (!token || !isCitizen) return
    try {
      const response = await api.get('/services/', { params: { limit: 100 } })
      setServices(response.data)
    } catch (requestError) {
      const detail = requestError.response?.data?.detail
      setError(typeof detail === 'string' ? detail : 'Unable to load active government services.')
    }
  }, [isCitizen, token])

  useEffect(() => {
    const timer = setTimeout(() => {
      loadRequests()
      loadAdminData()
      loadServices()
    }, 0)
    return () => clearTimeout(timer)
  }, [loadAdminData, loadRequests, loadServices])

  async function openRequest(requestId) {
    const requestVersion = detailsRequest.current + 1
    detailsRequest.current = requestVersion
    setSelectedId(requestId)
    setSelected(null)
    setHistory([])
    setAdminHistory([])
    setDocuments([])
    setError('')
    setDetailsLoading(true)
    try {
      const [requestResponse, historyResponse, documentResponse] = await Promise.all([
        api.get(`/service-requests/${requestId}`),
        api.get(`/service-requests/${requestId}/history`),
        api.get(`/service-requests/${requestId}/documents`),
      ])
      if (requestVersion !== detailsRequest.current) return
      setSelected(requestResponse.data)
      setHistory(historyResponse.data)
      setDocuments(documentResponse.data)
      setReviewStatus(getServiceRequestStatusOptions(requestResponse.data.status)[0] || '')
      setAssignedOfficerId('')
      setDueAt(requestResponse.data.due_at ? toLocalDateTimeInput(requestResponse.data.due_at) : '')
      setInformationRequest('')
      setInformationInternalRemark('')
      setCitizenResponse('')
      setDocumentType('')
      setDocumentFile(null)
      if (isAdmin) {
        const auditResponse = await api.get('/service-requests/admin/history', {
          params: { service_request_id: requestId, limit: 100 },
        })
        if (requestVersion === detailsRequest.current) setAdminHistory(auditResponse.data)
      }
    } catch (requestError) {
      if (requestVersion !== detailsRequest.current) return
      const detail = requestError.response?.data?.detail
      setError(typeof detail === 'string' ? detail : 'Unable to load service request details.')
    } finally {
      if (requestVersion === detailsRequest.current) setDetailsLoading(false)
    }
  }

  async function refreshSelected() {
    await loadRequests()
    if (selectedId !== null) await openRequest(selectedId)
    if (isAdmin) await loadAdminData()
  }

  async function createDraft(event) {
    event.preventDefault()
    setActionLoading(true)
    setError('')
    try {
      const response = await api.post('/service-requests/', {
        service_id: Number(serviceId),
        request_details: requestDetails.trim(),
      })
      toast('Service request draft created.')
      setRequestDetails('')
      await loadRequests()
      await openRequest(response.data.id)
    } catch (requestError) {
      const detail = requestError.response?.data?.detail
      setError(typeof detail === 'string' ? detail : 'Unable to create the service request.')
    } finally {
      setActionLoading(false)
    }
  }

  async function performAction(action, successMessage) {
    setActionLoading(true)
    setError('')
    try {
      await action()
      toast(successMessage)
      await refreshSelected()
      return true
    } catch (requestError) {
      const detail = requestError.response?.data?.detail
      setError(typeof detail === 'string' ? detail : 'Unable to update the service request.')
      return false
    } finally {
      setActionLoading(false)
    }
  }

  async function submitRequest(requestId) {
    await performAction(
      () => api.post(`/service-requests/${requestId}/submit`),
      'Service request submitted for review.',
    )
  }

  async function updateStatus(event) {
    event.preventDefault()
    const succeeded = await performAction(
      () => api.patch(`/service-requests/${selected.id}/status`, {
        status: reviewStatus,
        public_message: publicRemark.trim(),
        internal_remark: internalRemark.trim() || null,
      }),
      'Service request status updated.',
    )
    if (succeeded) {
      setPublicRemark('')
      setInternalRemark('')
    }
  }

  async function requestAdditionalInformation(event) {
    event.preventDefault()
    const succeeded = await performAction(
      () => api.post(`/service-requests/${selected.id}/additional-information`, {
        public_message: informationRequest.trim(),
        internal_remark: informationInternalRemark.trim() || null,
      }),
      'Additional information requested from the citizen.',
    )
    if (succeeded) {
      setInformationRequest('')
      setInformationInternalRemark('')
    }
  }

  async function respondToInformationRequest(event) {
    event.preventDefault()
    const succeeded = await performAction(
      () => api.post(`/service-requests/${selected.id}/additional-information/response`, {
        message: citizenResponse.trim(),
      }),
      'Your response was added to the service request.',
    )
    if (succeeded) setCitizenResponse('')
  }

  async function assignRequest(event) {
    event.preventDefault()
    const payload = { officer_id: Number(assignedOfficerId) }
    if (dueAt) payload.due_at = new Date(dueAt).toISOString()
    const succeeded = await performAction(
      () => api.post(`/service-requests/${selected.id}/assign`, payload),
      'Service request assignment updated.',
    )
    if (succeeded) setAssignedOfficerId('')
  }

  async function uploadDocument(event) {
    event.preventDefault()
    if (!documentFile) return
    const form = event.currentTarget
    const formData = new FormData()
    formData.append('file', documentFile)
    formData.append('document_type', documentType || selected.required_documents[0] || 'Supporting document')
    const succeeded = await performAction(
      () => api.post(`/service-requests/${selected.id}/documents`, formData),
      'Supporting document uploaded to private storage.',
    )
    if (succeeded) {
      setDocumentFile(null)
      form.reset()
    }
  }

  async function downloadDocument(document) {
    setActionLoading(true)
    setError('')
    try {
      const response = await api.get(
        `/service-requests/${selected.id}/documents/${document.id}/download`,
        { responseType: 'blob' },
      )
      const url = window.URL.createObjectURL(response.data)
      const link = window.document.createElement('a')
      link.href = url
      link.download = `civicai-service-request-document-${document.id}${document.file_extension}`
      window.document.body.appendChild(link)
      link.click()
      link.remove()
      setTimeout(() => window.URL.revokeObjectURL(url), 1000)
      await openRequest(selected.id)
    } catch (requestError) {
      const detail = requestError.response?.data?.detail
      setError(typeof detail === 'string' ? detail : 'Unable to download this private document.')
    } finally {
      setActionLoading(false)
    }
  }

  if (!token || !user) {
    return <div className="content empty-state"><span className="empty-icon"><Icon name="file" size={28} /></span><h2>Sign in to manage service requests</h2><p>Request tracking is available to authenticated citizens, officers, and administrators.</p><button className="primary-button" onClick={() => setAuthMode('login')}>Sign in</button></div>
  }

  const statusOptions = getServiceRequestStatusOptions(selected?.status)
  const canRequestInformation = ['UNDER_REVIEW', 'RESUBMITTED', 'IN_PROGRESS'].includes(selected?.status)
  const canUploadDocuments = isCitizen && selected && !['COMPLETED', 'REJECTED'].includes(selected.status)
  const requiredDocumentTypes = selected?.required_documents?.length
    ? selected.required_documents
    : ['Supporting document']

  return (
    <div className="content service-requests-content">
      {isAdmin && statistics && (
        <div className="service-request-statistics">
          <div className="metric-card"><span>Total requests</span><strong>{statistics.total}</strong></div>
          <div className="metric-card"><span>Pending</span><strong>{statistics.pending}</strong></div>
          <div className="metric-card"><span>Completed</span><strong>{statistics.completed}</strong></div>
          <div className="metric-card"><span>Rejected</span><strong>{statistics.rejected}</strong></div>
          <div className="metric-card accent"><span>Overdue (assigned due date passed)</span><strong>{statistics.overdue}</strong></div>
        </div>
      )}

      {isCitizen && (
        <form className="service-request-create" onSubmit={createDraft}>
          <div><span className="card-kicker">New service request</span><h2>Create a tracking draft</h2><p>Submitting creates a CivicAI request record. It does not submit an application to an external government portal.</p></div>
          <label>Government service
            <select value={serviceId} onChange={event => setServiceId(event.target.value)} required>
              <option value="">Select an active service</option>
              {services.map(service => <option key={service.id} value={service.id}>{service.name} · {service.department.department_name}</option>)}
            </select>
          </label>
          <label>Request details<textarea value={requestDetails} onChange={event => setRequestDetails(event.target.value)} minLength="1" maxLength="4000" required placeholder="Describe the service you are requesting. Do not include passwords or payment details." /></label>
          <button className="primary-button" type="submit" disabled={actionLoading || !services.length}>{actionLoading ? 'Saving…' : 'Create draft'}</button>
          {!services.length && <p className="advisory-note">No active services are available. Browse the Government services directory for approved listings.</p>}
        </form>
      )}

      {isAdmin && (
        <section className="service-request-filters">
          <div className="section-heading"><div><span className="card-kicker">Administration</span><h2>Filter service requests</h2></div></div>
          <div className="analytics-filters service-request-filter-grid">
            <label>Department<select value={filters.department_id} onChange={event => { setOffset(0); setFilters({ ...filters, department_id: event.target.value }) }}><option value="">All departments</option>{departments.map(item => <option key={item.id} value={item.id}>{item.department_name}</option>)}</select></label>
            <label>Officer<select value={filters.officer_id} onChange={event => { setOffset(0); setFilters({ ...filters, officer_id: event.target.value }) }}><option value="">All officers</option>{officers.filter(item => !filters.department_id || String(item.department_id) === filters.department_id).map(item => <option key={item.id} value={item.id}>{item.name} · {item.department_name}</option>)}</select></label>
            <label>Status<select value={filters.status} onChange={event => { setOffset(0); setFilters({ ...filters, status: event.target.value }) }}><option value="">All statuses</option>{Object.entries(serviceRequestStatusLabels).map(([value, label]) => <option key={value} value={value}>{label}</option>)}</select></label>
            <label>Created from<input type="date" value={filters.created_from} onChange={event => { setOffset(0); setFilters({ ...filters, created_from: event.target.value }) }} /></label>
            <label>Created through<input type="date" value={filters.created_to} onChange={event => { setOffset(0); setFilters({ ...filters, created_to: event.target.value }) }} /></label>
          </div>
        </section>
      )}

      {error && <div className="classification-error" role="alert">{error}</div>}
      <div className="service-request-layout">
        <section className="service-request-list-panel">
          <div className="section-heading"><div><span className="card-kicker">{isOfficer ? 'Assigned to you' : isAdmin ? 'All departments' : 'Citizen portal'}</span><h2>{isOfficer ? 'Assigned requests' : isAdmin ? 'Service requests' : 'My requests'}</h2></div><span className="result-count">{total} total</span></div>
          {loading ? <div className="loading">Loading service requests…</div> : requests.length === 0 ? <div className="empty-inline"><p>No service requests match this view.</p></div> :
            <div className="service-request-list">{requests.map(item => (
              <button className={selectedId === item.id ? 'service-request-row selected' : 'service-request-row'} key={item.id} onClick={() => openRequest(item.id)}>
                <span><strong>{item.service_name}</strong><small>{item.reference_number} · {item.department_name}</small></span>
                <span className={`service-request-status status-${item.status.toLowerCase()}`}>{serviceRequestStatusLabels[item.status]}</span>
              </button>
            ))}</div>}
          <div className="service-request-pagination">
            <button className="secondary-button" disabled={offset === 0 || loading} onClick={() => setOffset(Math.max(0, offset - 20))}>Previous</button>
            <small>{total ? `${offset + 1}–${Math.min(offset + requests.length, total)} of ${total}` : '0 requests'}</small>
            <button className="secondary-button" disabled={offset + requests.length >= total || loading} onClick={() => setOffset(offset + 20)}>Next</button>
          </div>
        </section>

        <section className="service-request-detail-panel">
          {!selectedId ? <div className="empty-inline"><p>Select a service request to view its details and status timeline.</p></div> :
            detailsLoading || !selected ? <div className="loading">Loading request details…</div> : (
              <>
                <div className="service-request-detail-heading">
                  <div><span className="card-kicker">{selected.reference_number}</span><h2>{selected.service_name}</h2><p>{selected.department_name}{selected.assigned_officer_name ? ` · Assigned to ${selected.assigned_officer_name}` : ''}</p></div>
                  <span className={`service-request-status status-${selected.status.toLowerCase()}`}>{serviceRequestStatusLabels[selected.status]}</span>
                </div>
                <div className="service-request-description"><strong>Request details</strong><p>{selected.request_details}</p><small>Created {new Date(selected.created_at).toLocaleString()}{selected.due_at ? ` · Due ${new Date(selected.due_at).toLocaleString()}` : ''}</small></div>

                {isCitizen && selected.status === 'DRAFT' && <button className="primary-button" disabled={actionLoading} onClick={() => submitRequest(selected.id)}>Submit request</button>}

                {canProcess && statusOptions.length > 0 && (
                  <form className="service-request-action-form" onSubmit={updateStatus}>
                    <h3>Update processing status</h3>
                    <label>New status<select value={reviewStatus} onChange={event => setReviewStatus(event.target.value)}>{statusOptions.map(value => <option key={value} value={value}>{serviceRequestStatusLabels[value]}</option>)}</select></label>
                    <label>Citizen-visible message<textarea value={publicRemark} onChange={event => setPublicRemark(event.target.value)} maxLength="4000" required placeholder="Explain the status update to the citizen." /></label>
                    <label>Internal officer remark<textarea value={internalRemark} onChange={event => setInternalRemark(event.target.value)} maxLength="2000" placeholder="Optional internal note; hidden from citizens." /></label>
                    <button className="primary-button" type="submit" disabled={actionLoading || !publicRemark.trim()}>Save status update</button>
                  </form>
                )}

                {canProcess && canRequestInformation && (
                  <form className="service-request-action-form" onSubmit={requestAdditionalInformation}>
                    <h3>Request additional information</h3>
                    <label>Citizen-visible request<textarea value={informationRequest} onChange={event => setInformationRequest(event.target.value)} maxLength="4000" required placeholder="Specify the information needed." /></label>
                    <label>Internal officer remark<textarea value={informationInternalRemark} onChange={event => setInformationInternalRemark(event.target.value)} maxLength="2000" placeholder="Optional internal note; hidden from citizens." /></label>
                    <button className="secondary-button" type="submit" disabled={actionLoading || !informationRequest.trim()}>Request information</button>
                  </form>
                )}

                {isCitizen && selected.status === 'ADDITIONAL_INFORMATION_REQUIRED' && (
                  <form className="service-request-action-form" onSubmit={respondToInformationRequest}>
                    <h3>Respond to information request</h3>
                    <p>{history.filter(item => item.event_type === 'additional_information_requested').slice(-1)[0]?.public_message || 'Additional information was requested.'}</p>
                    <label>Your response<textarea value={citizenResponse} onChange={event => setCitizenResponse(event.target.value)} maxLength="4000" required placeholder="Provide only the requested information." /></label>
                    <button className="primary-button" type="submit" disabled={actionLoading || !citizenResponse.trim()}>Send response</button>
                  </form>
                )}

                {isAdmin && !['DRAFT', 'COMPLETED', 'REJECTED'].includes(selected.status) && (
                  <form className="service-request-action-form" onSubmit={assignRequest}>
                    <h3>Assign or reassign officer</h3>
                    {selected.assigned_officer_name && <p>Current officer: {selected.assigned_officer_name}</p>}
                    <label>Department officer<select value={assignedOfficerId} onChange={event => setAssignedOfficerId(event.target.value)} required><option value="">Choose an active officer</option>{officers.filter(item => item.department_name === selected.department_name).map(item => <option key={item.id} value={item.id}>{item.name} · {item.department_name}</option>)}</select></label>
                    <label>Due date<input type="datetime-local" value={dueAt} onChange={event => setDueAt(event.target.value)} /></label>
                    <button className="secondary-button" type="submit" disabled={actionLoading || !assignedOfficerId}>Save assignment</button>
                  </form>
                )}

                <section className="service-request-documents">
                  <h3>Supporting documents</h3>
                  {documents.length === 0 ? <p>No supporting documents have been uploaded.</p> : documents.map(document => (
                    <div className="service-request-document" key={document.id}>
                      <div><strong>{document.document_type}</strong><small>{Math.ceil(document.size_bytes / 1024)} KB · {document.security_scan_status.replaceAll('_', ' ')}</small>
                        {document.security_scan_status === 'NOT_CONFIGURED' && <small className="document-security-warning">No malware scanner is configured; this file has not been verified.</small>}
                        {document.security_scan_status === 'ERROR' && <small className="document-security-warning">The configured security scan failed; this file is not marked clean.</small>}
                      </div>
                      <button className="text-button" type="button" onClick={() => downloadDocument(document)} disabled={actionLoading}>Secure download</button>
                    </div>
                  ))}
                  {canUploadDocuments && (
                    <form className="service-request-upload" onSubmit={uploadDocument}>
                      <label>Document type<select value={documentType || requiredDocumentTypes[0]} onChange={event => setDocumentType(event.target.value)}>{requiredDocumentTypes.map(item => <option key={item} value={item}>{item}</option>)}</select></label>
                      <label>File (PDF, PNG, or JPEG)<input type="file" accept=".pdf,.png,.jpg,.jpeg,application/pdf,image/png,image/jpeg" onChange={event => setDocumentFile(event.target.files?.[0] || null)} required /></label>
                      <button className="secondary-button" type="submit" disabled={actionLoading || !documentFile}>Upload private document</button>
                    </form>
                  )}
                </section>

                <section className="service-request-timeline">
                  <h3>Request history</h3>
                  {(isAdmin ? adminHistory : history).map(entry => (
                    <article className="service-request-history-entry" key={entry.id}>
                      <span className="timeline-marker"></span>
                      <div><strong>{serviceRequestEventLabels[entry.event_type] || entry.event_type}</strong><small>{new Date(entry.created_at).toLocaleString()}{isAdmin && entry.actor_name ? ` · ${entry.actor_name} (${entry.actor_role})` : ''}</small>
                        {entry.public_message && <p>{entry.public_message}</p>}
                        {canProcess && entry.internal_remark && <p className="internal-remark">{entry.internal_remark}</p>}
                      </div>
                    </article>
                  ))}
                </section>
              </>
            )}
        </section>
      </div>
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

function Schemes({ token, user, lang, t, initialQuery = '', initialCategory = '', setAuthMode, setView, toast }) {
  const [schemes, setSchemes] = useState([])
  const [isPreviewCatalog, setIsPreviewCatalog] = useState(false)
  const [query, setQuery] = useState(initialQuery)
  const [categoryFilter, setCategoryFilter] = useState(initialCategory)
  const [loading, setLoading] = useState(true)
  const [seeding, setSeeding] = useState(false)
  const [showCreateForm, setShowCreateForm] = useState(false)
  const [newScheme, setNewScheme] = useState({
    name: '',
    category: 'Agriculture',
    description: '',
    eligibility_criteria: '',
    required_documents: '',
    application_procedure: '',
    source_url: 'https://ap.gov.in',
  })
  const [selected, setSelected] = useState(null)

  const loadSchemes = useCallback(async (searchQuery = '', categoryValue = '') => {
    setLoading(true)
    try {
      const trimmed = searchQuery.trim()
      const response = await api.get(trimmed ? '/schemes/search' : '/schemes/', {
        params: {
          limit: 100,
          ...(trimmed ? { q: trimmed } : {}),
          ...(categoryValue ? { category: categoryValue } : {}),
        },
      })
      const apiRows = Array.isArray(response.data) ? response.data : []
      if (apiRows.length > 0) {
        setSchemes(apiRows)
        setIsPreviewCatalog(false)
      } else if (!trimmed && !categoryValue) {
        setSchemes(FALLBACK_SCHEMES_CATALOG)
        setIsPreviewCatalog(true)
      } else {
        // Also check whether DB truly has 0 records vs just filtered out
        const checkAll = await api.get('/schemes/', { params: { limit: 1 } })
        if (Array.isArray(checkAll.data) && checkAll.data.length === 0) {
          const filteredFallback = FALLBACK_SCHEMES_CATALOG.filter(item => {
            const matchesCat = !categoryValue || item.category.toLowerCase() === categoryValue.toLowerCase()
            const localized = getSchemeLocalized(item, lang)
            const matchesQuery =
              !trimmed ||
              item.name.toLowerCase().includes(trimmed.toLowerCase()) ||
              item.category.toLowerCase().includes(trimmed.toLowerCase()) ||
              localized.title.toLowerCase().includes(trimmed.toLowerCase())
            return matchesCat && matchesQuery
          })
          setSchemes(filteredFallback)
          setIsPreviewCatalog(true)
        } else {
          setSchemes([])
          setIsPreviewCatalog(false)
        }
      }
    } catch {
      const trimmed = searchQuery.trim().toLowerCase()
      const filteredFallback = FALLBACK_SCHEMES_CATALOG.filter(item => {
        const matchesCat = !categoryValue || item.category.toLowerCase() === categoryValue.toLowerCase()
        const matchesQuery =
          !trimmed ||
          item.name.toLowerCase().includes(trimmed) ||
          item.category.toLowerCase().includes(trimmed)
        return matchesCat && matchesQuery
      })
      setSchemes(filteredFallback)
      setIsPreviewCatalog(true)
    } finally {
      setLoading(false)
    }
  }, [lang])

  useEffect(() => {
    const timer = setTimeout(() => loadSchemes(query, categoryFilter), 0)
    return () => clearTimeout(timer)
  }, [loadSchemes, query, categoryFilter])

  async function handleSearchSubmit(event) {
    event.preventDefault()
    await loadSchemes(query, categoryFilter)
  }

  async function importOfficialSchemes() {
    setSeeding(true)
    try {
      const response = await api.post('/schemes/seed-defaults')
      const count = Array.isArray(response.data) ? response.data.length : 0
      toast(count > 0 ? `Imported ${count} official schemes into database.` : 'Official schemes already exist in database.')
      await loadSchemes(query, categoryFilter)
    } catch (err) {
      toast(err.response?.data?.detail || 'Unable to import official schemes.')
    } finally {
      setSeeding(false)
    }
  }

  async function createSchemeRecord(event) {
    event.preventDefault()
    try {
      const docs = newScheme.required_documents
        .split(',')
        .map(d => d.trim())
        .filter(Boolean)
      await api.post('/schemes/', {
        ...newScheme,
        required_documents: docs.length > 0 ? docs : ['Aadhaar Card'],
        last_verified_at: new Date().toISOString().slice(0, 10),
        eligibility_rules: {},
      })
      toast('Government scheme added successfully.')
      setShowCreateForm(false)
      setNewScheme({
        name: '',
        category: 'Agriculture',
        description: '',
        eligibility_criteria: '',
        required_documents: '',
        application_procedure: '',
        source_url: 'https://ap.gov.in',
      })
      await loadSchemes(query, categoryFilter)
    } catch (err) {
      const detail = err.response?.data?.detail
      toast(typeof detail === 'string' ? detail : detail?.[0]?.msg || 'Could not create scheme.')
    }
  }

  return (
    <div className="content">
      {isPreviewCatalog && (
        <div className="preview-banner">
          <span>{t.schemes.previewNotice}</span>
          {user?.role === 'admin' && (
            <button type="button" className="gold-button" onClick={importOfficialSchemes} disabled={seeding}>
              {seeding ? t.schemes.importing : t.schemes.importBtn}
            </button>
          )}
        </div>
      )}

      {user?.role === 'admin' && (
        <div style={{ display: 'flex', gap: '10px', flexWrap: 'wrap', marginBottom: '12px' }}>
          <button type="button" className="secondary-button" onClick={() => setShowCreateForm(v => !v)}>
            {t.schemes.addSchemeBtn}
          </button>
          {!isPreviewCatalog && (
            <button type="button" className="secondary-button" onClick={importOfficialSchemes} disabled={seeding}>
              {seeding ? t.schemes.importing : t.schemes.importBtn}
            </button>
          )}
        </div>
      )}

      {showCreateForm && user?.role === 'admin' && (
        <form className="complaint-form" onSubmit={createSchemeRecord} style={{ marginBottom: '18px' }}>
          <div className="form-heading">
            <div><span className="card-kicker">Admin catalog</span><h2>Add Government Scheme</h2></div>
            <button type="button" className="modal-close static" onClick={() => setShowCreateForm(false)}>×</button>
          </div>
          <label>Scheme Name<input value={newScheme.name} onChange={e => setNewScheme({ ...newScheme, name: e.target.value })} required minLength="2" /></label>
          <label>Category
            <select value={newScheme.category} onChange={e => setNewScheme({ ...newScheme, category: e.target.value })} style={{ width: '100%', height: '42px', marginTop: '7px', border: '1px solid var(--line)', borderRadius: '8px', padding: '0 10px' }}>
              {SCHEME_CATEGORIES.map(cat => <option key={cat.id} value={cat.id}>{cat.id}</option>)}
            </select>
          </label>
          <label>Description<textarea value={newScheme.description} onChange={e => setNewScheme({ ...newScheme, description: e.target.value })} required /></label>
          <label>Eligibility Criteria<textarea value={newScheme.eligibility_criteria} onChange={e => setNewScheme({ ...newScheme, eligibility_criteria: e.target.value })} required /></label>
          <label>Required Documents (comma separated)<input value={newScheme.required_documents} onChange={e => setNewScheme({ ...newScheme, required_documents: e.target.value })} placeholder="Aadhaar Card, Rice Card, Bank Passbook" /></label>
          <label>Application Procedure<textarea value={newScheme.application_procedure} onChange={e => setNewScheme({ ...newScheme, application_procedure: e.target.value })} required /></label>
          <label>Official HTTPS Source URL<input type="url" value={newScheme.source_url} onChange={e => setNewScheme({ ...newScheme, source_url: e.target.value })} required /></label>
          <div className="form-actions">
            <button type="button" className="secondary-button" onClick={() => setShowCreateForm(false)}>Cancel</button>
            <button type="submit" className="primary-button">Publish Scheme</button>
          </div>
        </form>
      )}

      <form className="scheme-search" onSubmit={handleSearchSubmit}>
        <Icon name="search" size={20} />
        <input value={query} onChange={event => setQuery(event.target.value)} placeholder={t.nav.searchPlaceholder} />
        <button className="primary-button" type="submit">{t.nav.searchBtn}</button>
      </form>

      <div className="scheme-filter-pills">
        <button
          type="button"
          className={`tag-chip ${categoryFilter === '' ? 'active' : ''}`}
          onClick={() => setCategoryFilter('')}
        >
          {t.categoriesSection.allCategories}
        </button>
        {SCHEME_CATEGORIES.map(cat => (
          <button
            key={cat.id}
            type="button"
            className={`tag-chip ${categoryFilter.toLowerCase() === cat.id.toLowerCase() ? 'active' : ''}`}
            onClick={() => setCategoryFilter(cat.id)}
          >
            {cat.icon} {lang === 'te' ? cat.labelTe : cat.id}
          </button>
        ))}
      </div>

      <div className="section-heading scheme-heading">
        <div>
          <span className="card-kicker">{t.schemes.headingKicker}</span>
          <h2>{t.schemes.headingTitle}</h2>
        </div>
        <span className="result-count">{schemes.length} {t.schemes.results}</span>
      </div>

      {loading ? (
        <div className="loading">{t.schemes.loading}</div>
      ) : schemes.length === 0 ? (
        <div className="empty-inline">
          <p>{t.schemes.empty}</p>
          <button type="button" className="secondary-button" onClick={() => { setQuery(''); setCategoryFilter('') }}>
            {t.schemes.clearFilters}
          </button>
        </div>
      ) : (
        <div className="scheme-grid">
          {schemes.map(scheme => (
            <SchemeCard key={scheme.id} scheme={scheme} lang={lang} t={t} onOpen={() => setSelected(scheme)} />
          ))}
        </div>
      )}

      {selected && (
        <SchemeModal
          scheme={selected}
          token={token}
          lang={lang}
          t={t}
          setAuthMode={setAuthMode}
          setView={setView}
          toast={toast}
          onClose={() => setSelected(null)}
        />
      )}
    </div>
  )
}

function EligibilityMatcher({ token, lang, t, setAuthMode, setView, toast }) {
  const [schemes, setSchemes] = useState([])
  const [profile, setProfile] = useState({ age: '30', annual_income: '120000', state: 'Andhra Pradesh', gender: '', category: '' })
  const [selected, setSelected] = useState(null)

  useEffect(() => {
    api
      .get('/schemes/', { params: { limit: 100 } })
      .then(res => {
        const rows = Array.isArray(res.data) && res.data.length > 0 ? res.data : FALLBACK_SCHEMES_CATALOG
        setSchemes(rows)
      })
      .catch(() => setSchemes(FALLBACK_SCHEMES_CATALOG))
  }, [])

  const matchedSchemes = schemes
    .filter(item => !profile.category || item.category.toLowerCase() === profile.category.toLowerCase())
    .map(item => ({ item, verdict: evaluateLocalEligibility(item, profile) }))
    .filter(entry => entry.verdict !== 'no_match')

  return (
    <div className="content">
      <section className="eligibility-finder-card">
        <span className="card-kicker">{t.suggestions.kicker}</span>
        <h2 style={{ margin: '6px 0 6px', color: 'var(--navy)' }}>{t.suggestions.title}</h2>
        <p style={{ margin: 0, color: 'var(--muted)', fontSize: '0.9rem' }}>{t.suggestions.subtitle}</p>
        <div className="eligibility-finder-grid">
          <label>
            {t.suggestions.ageLabel}
            <input type="number" min="0" max="120" value={profile.age} onChange={e => setProfile({ ...profile, age: e.target.value })} />
          </label>
          <label>
            {t.suggestions.incomeLabel}
            <input type="number" min="0" value={profile.annual_income} onChange={e => setProfile({ ...profile, annual_income: e.target.value })} />
          </label>
          <label>
            {t.suggestions.stateLabel}
            <input value={profile.state} onChange={e => setProfile({ ...profile, state: e.target.value })} />
          </label>
          <label>
            {t.suggestions.genderLabel}
            <select value={profile.gender} onChange={e => setProfile({ ...profile, gender: e.target.value })}>
              <option value="">{t.suggestions.allGenders}</option>
              <option value="Female">{t.suggestions.female}</option>
              <option value="Male">{t.suggestions.male}</option>
            </select>
          </label>
          <label>
            {t.suggestions.categoryLabel}
            <select value={profile.category} onChange={e => setProfile({ ...profile, category: e.target.value })}>
              <option value="">{t.categoriesSection.allCategories}</option>
              {SCHEME_CATEGORIES.map(cat => (
                <option key={cat.id} value={cat.id}>{lang === 'te' ? cat.labelTe : cat.id}</option>
              ))}
            </select>
          </label>
        </div>
      </section>

      <div className="section-heading">
        <div>
          <span className="card-kicker">{t.suggestions.matchedHeading}</span>
          <h2>{matchedSchemes.length} {t.schemes.results}</h2>
        </div>
      </div>

      <div className="scheme-grid">
        {matchedSchemes.map(({ item, verdict }) => (
          <SchemeCard
            key={item.id}
            scheme={item}
            lang={lang}
            t={t}
            matchBadge={verdict === 'match' ? t.suggestions.matchBadge : t.suggestions.reviewBadge}
            onOpen={() => setSelected(item)}
          />
        ))}
      </div>

      {selected && (
        <SchemeModal
          scheme={selected}
          token={token}
          lang={lang}
          t={t}
          setAuthMode={setAuthMode}
          setView={setView}
          toast={toast}
          onClose={() => setSelected(null)}
        />
      )}
    </div>
  )
}

function SchemeCard({ scheme, lang = 'en', t, matchBadge = null, onOpen }) {
  const info = getSchemeLocalized(scheme, lang)
  return (
    <article className="scheme-card">
      <div className="scheme-card-top">
        <span className="category-badge">{info.categoryLabel}</span>
        <span className={`verification ${scheme.verification_status}`}>
          {matchBadge || scheme.verification_status}
        </span>
      </div>
      <h3>{info.title}</h3>
      {info.secondaryTitle && <small style={{ color: 'var(--muted)', fontSize: '0.74rem', marginTop: '-4px' }}>{info.secondaryTitle}</small>}
      {info.benefit && <span className="scheme-benefit-pill">{info.benefit}</span>}
      <p>{info.description}</p>
      <button type="button" className="text-button" onClick={onOpen}>
        {t?.schemes?.viewDetails || 'View details'} <Icon name="arrow" size={16} />
      </button>
    </article>
  )
}

function SchemeModal({ scheme, token, lang = 'en', t, setAuthMode, setView, toast, onClose }) {
  const info = getSchemeLocalized(scheme, lang)
  const [profile, setProfile] = useState({ age: '', annual_income: '', state: 'Andhra Pradesh', gender: '', category: '' })
  const [assessment, setAssessment] = useState(null)
  const [assessmentError, setAssessmentError] = useState('')
  const [assessing, setAssessing] = useState(false)
  const [trackingApplicationId, setTrackingApplicationId] = useState(null)
  const [trackingLoading, setTrackingLoading] = useState(false)
  const [trackingError, setTrackingError] = useState('')

  async function startApplicationTracking() {
    if (scheme.is_preview || scheme.id < 0) {
      setTrackingError(t.schemes.previewTrackBlocked)
      return
    }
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
    if (scheme.is_preview || scheme.id < 0) {
      const localVerdict = evaluateLocalEligibility(scheme, profile)
      setAssessment({
        assessment: localVerdict === 'match' ? 'potential_match' : localVerdict === 'no_match' ? 'not_match' : 'needs_review',
        application_guidance: 'Review the official source and required documents before applying.',
        disclaimer: 'Preview advisory check based on scheme catalog rules.',
        missing_criteria: [],
      })
      setAssessing(false)
      return
    }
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
        <button type="button" className="modal-close" onClick={onClose}>×</button>
        <span className="category-badge">{info.categoryLabel}</span>
        <h2>{info.title}</h2>
        {info.secondaryTitle && <p style={{ marginTop: '-4px', fontSize: '0.84rem' }}>{info.secondaryTitle}</p>}
        <p>{info.description}</p>
        <div className="scheme-detail"><h3>{t.schemes.eligibility}</h3><p>{scheme.eligibility_criteria}</p></div>
        <div className="scheme-detail"><h3>{t.schemes.requiredDocs}</h3>{scheme.required_documents?.length ? <ul>{scheme.required_documents.map((document, index) => <li key={index}>{document}</li>)}</ul> : <p>Not specified.</p>}</div>
        <div className="scheme-detail"><h3>{t.schemes.howToApply}</h3><p>{scheme.application_procedure}</p></div>
        <div className="eligibility-assessment">
          <h3>{t.schemes.syntheticTitle}</h3>
          <p>{t.schemes.syntheticNote}</p>
          <form onSubmit={assessEligibility}>
            <label>{t.schemes.age}<input type="number" min="0" max="120" value={profile.age} onChange={event => setProfile({ ...profile, age: event.target.value })} required /></label>
            <label>{t.schemes.income}<input type="number" min="0" value={profile.annual_income} onChange={event => setProfile({ ...profile, annual_income: event.target.value })} required /></label>
            <label>{t.schemes.state}<input value={profile.state} onChange={event => setProfile({ ...profile, state: event.target.value })} placeholder="Andhra Pradesh" /></label>
            <button className="secondary-button" type="submit" disabled={assessing}>{assessing ? t.schemes.assessing : t.schemes.checkBtn}</button>
          </form>
          {assessmentError && <div className="classification-error" role="alert">{assessmentError}</div>}
          {assessment && <div className="eligibility-result"><strong>{assessment.assessment.replaceAll('_', ' ')}</strong><p>{assessment.application_guidance}</p><small>{assessment.disclaimer}</small>{assessment.missing_criteria?.length > 0 && <p><b>Missing or unconfirmed:</b> {assessment.missing_criteria.join(', ')}</p>}</div>}
        </div>
        <div className="application-tracking-start">
          <strong>{t.schemes.trackTitle}</strong>
          <p>{t.schemes.trackNote}</p>
          <button className="secondary-button" type="button" onClick={startApplicationTracking} disabled={trackingLoading}>
            {trackingLoading ? 'Starting…' : t.schemes.startTracking}
          </button>
          {trackingError && <div className="classification-error" role="alert">{trackingError}</div>}
        </div>
        <a className="primary-button" href={scheme.source_url} target="_blank" rel="noreferrer">{t.schemes.visitOfficial} <Icon name="arrow" size={17} /></a>
      </article>
    </div>
  )
}

export default App
