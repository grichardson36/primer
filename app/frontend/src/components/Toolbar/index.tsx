import { HealthScoreBar } from '../HealthScoreBar'
import styles from './Toolbar.module.css'

interface ToolbarProps {
  health: number
  onLoad: () => void
  onOpenSettings: () => void
}

export function Toolbar({ health, onLoad, onOpenSettings }: ToolbarProps) {
  return (
    <div className={styles.toolbar}>
      <span className={styles.logo}>primer</span>
      <div className={styles.center}>
        <HealthScoreBar score={health} />
      </div>
      <div className={styles.right}>
        <button
          className={styles.iconButton}
          onClick={onOpenSettings}
          title="Settings"
          aria-label="Open settings"
        >
          ⚙
        </button>
        <button className={styles.button} onClick={onLoad}>
          Load
        </button>
      </div>
    </div>
  )
}
