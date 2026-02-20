import styles from './HealthScoreBar.module.css'

interface HealthScoreBarProps {
  score: number
}

export function HealthScoreBar({ score }: HealthScoreBarProps) {
  const colorClass =
    score >= 90 ? styles.green : score >= 70 ? styles.yellow : styles.red

  return (
    <div className={styles.container}>
      <span className={styles.label}>Health:</span>
      <span className={`${styles.score} ${colorClass}`}>{score}%</span>
    </div>
  )
}
