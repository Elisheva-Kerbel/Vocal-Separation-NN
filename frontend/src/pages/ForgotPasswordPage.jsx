import { useState } from 'react'
import { forgotPassword } from '../api/auth.js'

export default function ForgotPasswordPage({ t }) {
  const [email, setEmail] = useState('')
  const [busy, setBusy] = useState(false)
  const [sent, setSent] = useState(false)
  const [error, setError] = useState('')

  async function onSubmit(e) {
    e.preventDefault()
    setBusy(true)
    setError('')
    try {
      await forgotPassword(email)
      setSent(true)
    } catch (f) {
      setError(f.message)
    } finally {
      setBusy(false)
    }
  }

  return (
    <section className="hero">
      <div className="wrap" style={{ maxWidth: '28rem' }}>
        <div className="panel">
          <h2 style={{ marginBottom: '0.5rem' }}>{t('forgotPwTitle')}</h2>
          {sent ? (
            <div style={{ textAlign: 'center' }}>
              <p style={{ color: 'var(--ok)', fontWeight: 600, margin: '1rem 0' }}>{t('resetSent')}</p>
              <button className="btn secondary full" type="button" onClick={() => { window.location.hash = '#/' }}>
                {t('backToLogin')}
              </button>
            </div>
          ) : (
            <form onSubmit={onSubmit}>
              <p className="hint" style={{ marginBottom: '1rem' }}>{t('forgotPwSub')}</p>
              {error && <p className="error" role="alert">{error}</p>}
              <label className="field">
                <span>{t('emailLabel')}</span>
                <input type="email" value={email} onChange={e => setEmail(e.target.value)} required autoFocus />
              </label>
              <button className="btn full" type="submit" disabled={busy} style={{ marginTop: '0.5rem' }}>
                {busy ? t('sending') : t('sendResetLink')}
              </button>
              <p className="hint" style={{ textAlign: 'center', marginTop: '1rem' }}>
                <a href="#/" className="link">{t('backToLogin')}</a>
              </p>
            </form>
          )}
        </div>
      </div>
    </section>
  )
}
