import { useState, useCallback } from 'react'
import type { Settings } from '../../types'
import styles from './Settings.module.css'

const DEFAULT_NODE_TYPES = ['REQ', 'PRIM', 'CONTR', 'SCEN', 'ADR']
const MODEL_OPTIONS = [
  'claude-opus-4-6',
  'claude-sonnet-4-6',
  'claude-haiku-4-6',
]

interface SettingsProps {
  isOpen: boolean
  initialSettings: Settings
  onClose: () => void
  onSave: (settings: Settings) => void
}

export function Settings({
  isOpen,
  initialSettings,
  onClose,
  onSave,
}: SettingsProps) {
  const [apiKey, setApiKey] = useState(initialSettings.api_key ?? '')
  const [model, setModel] = useState(
    initialSettings.model ?? 'claude-opus-4-6'
  )
  const [watchedPaths, setWatchedPaths] = useState<string[]>(
    initialSettings.watched_paths ?? []
  )
  const [customTypes, setCustomTypes] = useState<string[]>(
    initialSettings.custom_node_types ?? []
  )
  const [newPath, setNewPath] = useState('')
  const [newType, setNewType] = useState('')
  const [testResult, setTestResult] = useState<{
    ok: boolean
    msg: string
  } | null>(null)

  const handleTestConnection = useCallback(async () => {
    setTestResult(null)
    try {
      const response = await fetch('/api/v0/settings')
      if (response.ok) {
        setTestResult({ ok: true, msg: 'Connection successful.' })
      } else {
        setTestResult({ ok: false, msg: `Server returned ${response.status}.` })
      }
    } catch {
      setTestResult({ ok: false, msg: 'Could not reach backend.' })
    }
  }, [])

  const handleAddPath = useCallback(() => {
    const trimmed = newPath.trim()
    if (!trimmed || watchedPaths.includes(trimmed)) return
    setWatchedPaths((prev) => [...prev, trimmed])
    setNewPath('')
  }, [newPath, watchedPaths])

  const handleRemovePath = useCallback((path: string) => {
    setWatchedPaths((prev) => prev.filter((p) => p !== path))
  }, [])

  const handleAddType = useCallback(() => {
    const trimmed = newType.trim().toUpperCase()
    if (!trimmed || customTypes.includes(trimmed) || DEFAULT_NODE_TYPES.includes(trimmed)) return
    setCustomTypes((prev) => [...prev, trimmed])
    setNewType('')
  }, [newType, customTypes])

  const handleRemoveType = useCallback((t: string) => {
    setCustomTypes((prev) => prev.filter((x) => x !== t))
  }, [])

  const handleSave = useCallback(async () => {
    const settings: Settings = {
      api_key: apiKey,
      model,
      watched_paths: watchedPaths,
      custom_node_types: customTypes,
      theme: 'warm',
    }
    try {
      await fetch('/api/v0/settings', {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(settings),
      })
    } catch {
      // best-effort
    }
    onSave(settings)
  }, [apiKey, model, watchedPaths, customTypes, onSave])

  if (!isOpen) return null

  return (
    <div className={styles.overlay} onClick={onClose}>
      <div
        className={styles.modal}
        onClick={(e) => e.stopPropagation()}
        role="dialog"
        aria-modal="true"
        aria-label="Settings"
      >
        <div className={styles.modalHeader}>
          <span className={styles.modalTitle}>Settings</span>
          <button className={styles.closeBtn} onClick={onClose} aria-label="Close settings">
            ×
          </button>
        </div>

        <div className={styles.body}>
          {/* LLM Section */}
          <div className={styles.section}>
            <div className={styles.sectionTitle}>LLM</div>
            <div className={styles.fieldGroup}>
              <label className={styles.label} htmlFor="apiKey">
                Anthropic API Key
              </label>
              <input
                id="apiKey"
                type="password"
                className={styles.input}
                value={apiKey}
                onChange={(e) => setApiKey(e.target.value)}
                placeholder="sk-ant-..."
                autoComplete="off"
              />
            </div>
            <button className={styles.testBtn} onClick={() => void handleTestConnection()}>
              Test connection
            </button>
            {testResult && (
              <span
                className={`${styles.testResult} ${testResult.ok ? '' : styles.testResultError}`}
              >
                {testResult.msg}
              </span>
            )}
            <div className={styles.fieldGroup}>
              <label className={styles.label} htmlFor="model">
                Model
              </label>
              <select
                id="model"
                className={styles.select}
                value={model}
                onChange={(e) => setModel(e.target.value)}
              >
                {MODEL_OPTIONS.map((m) => (
                  <option key={m} value={m}>
                    {m}
                  </option>
                ))}
              </select>
            </div>
          </div>

          {/* Watched Paths Section */}
          <div className={styles.section}>
            <div className={styles.sectionTitle}>Watched Paths</div>
            {watchedPaths.length > 0 ? (
              <div className={styles.pathList}>
                {watchedPaths.map((p) => (
                  <div key={p} className={styles.pathItem}>
                    <span className={styles.pathText}>{p}</span>
                    <button
                      className={styles.removeBtn}
                      onClick={() => handleRemovePath(p)}
                      aria-label={`Remove ${p}`}
                    >
                      ×
                    </button>
                  </div>
                ))}
              </div>
            ) : (
              <p style={{ fontSize: '12px', color: '#8A7060', margin: 0 }}>
                No paths configured. Add one below.
              </p>
            )}
            <div className={styles.addPathRow}>
              <input
                type="text"
                className={styles.addPathInput}
                placeholder="/path/to/specs"
                value={newPath}
                onChange={(e) => setNewPath(e.target.value)}
                onKeyDown={(e) => {
                  if (e.key === 'Enter') handleAddPath()
                }}
              />
              <button className={styles.addBtn} onClick={handleAddPath}>
                + Add path
              </button>
            </div>
          </div>

          {/* Node Types Section */}
          <div className={styles.section}>
            <div className={styles.sectionTitle}>Node Types</div>
            <div className={styles.chips}>
              {DEFAULT_NODE_TYPES.map((t) => (
                <span key={t} className={`${styles.chip} ${styles.chipReadOnly}`}>
                  {t}
                </span>
              ))}
              {customTypes.map((t) => (
                <span key={t} className={styles.chip}>
                  {t}
                  <button
                    className={styles.chipRemoveBtn}
                    onClick={() => handleRemoveType(t)}
                    aria-label={`Remove ${t}`}
                  >
                    ×
                  </button>
                </span>
              ))}
            </div>
            <div className={styles.addPathRow}>
              <input
                type="text"
                className={styles.addPathInput}
                placeholder="CUSTOM"
                value={newType}
                onChange={(e) => setNewType(e.target.value)}
                onKeyDown={(e) => {
                  if (e.key === 'Enter') handleAddType()
                }}
                style={{ fontFamily: 'inherit' }}
              />
              <button className={styles.addBtn} onClick={handleAddType}>
                + Add custom type
              </button>
            </div>
          </div>

          {/* Display Section */}
          <div className={styles.section}>
            <div className={styles.sectionTitle}>Display</div>
            <div className={styles.fieldGroup}>
              <label className={styles.label} htmlFor="theme">
                Theme
              </label>
              <select id="theme" className={styles.select} defaultValue="warm">
                <option value="warm">Warm (Anthropic)</option>
              </select>
            </div>
          </div>
        </div>

        <div className={styles.footer}>
          <button className={styles.cancelBtn} onClick={onClose}>
            Cancel
          </button>
          <button className={styles.saveBtn} onClick={() => void handleSave()}>
            Save settings
          </button>
        </div>
      </div>
    </div>
  )
}
