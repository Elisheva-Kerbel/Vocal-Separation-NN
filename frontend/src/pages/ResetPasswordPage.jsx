import { useState } from 'react'
import { Icons } from '../helpers.jsx'
import { resetPassword, MIN_PASSWORD_LENGTH } from '../api/auth.js'

export default function ResetPasswordPage({ t }) {
  const [password, setPassword] = useState('')
  const [showPw, setShowPw] = useState(false)
  const [busy, setBusy] = useState(false)
  const [done, setDone] = useState(false)
  const [error, setError] = useState('')

  const token = new URLSearchParams(window.location.hash.split('?')[1] || '').get('token')

  async function onSubmit(e) {
    e.preventDefault()
    if (!token) { setError(t('invalidToken')); return }
    setBusy(true)
    setError('')
    try {
      await resetPassword(token, password)
      setDone(true)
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
          <h2 style={{ marginBottom: '0.5rem' }}>{t('resetPwTitle')}</h2>
          {done ? (
            <div style={{ textAlign: 'center' }}>
              <p style={{ color: 'var(--ok)', fontWeight: 600, margin: '1rem 0' }}>{t('resetSuccess')}</p>
              <a href="#/" className="btn full">{t('signIn')}</a>
            </div>
          ) : !token ? (
            <div style={{ textAlign: 'center' }}>
              <p className="error">{t('invalidToken')}</p>
              <a href="#/forgot-password" className="btn secondary full" style={{ marginTop: '1rem' }}>
                {t('forgotPwTitle')}
              </a>
            </div>
          ) : (
            <form onSubmit={onSubmit}>
              <p className="hint" style={{ marginBottom: '1rem' }}>{t('resetPwSub')}</p>
              {error && <p className="error" role="alert">{error}</p>}
              <label className="field">
                <span>{t('passwordLabel')}</span>
                <div className="password-field">
                  <input type={showPw ? 'text' : 'password'} value={password}
                    onChange={e => setPassword(e.target.value)}
                    minLength={MIN_PASSWORD_LENGTH} required autoFocus />
                  <button type="button" className="password-toggle" onClick={() => setShowPw(!showPw)}
                    aria-label={showPw ? 'hide' : 'show'}>{showPw ? Icons.eyeOff : Icons.eye}</button>
                </div>
              </label>
              <button className="btn full" type="submit" disabled={busy} style={{ marginTop: '0.5rem' }}>
                {busy ? t('resetting') : t('resetPw')}
              </button>
            </form>
          )}
        </div>
      </div>
    </section>
  )
}
