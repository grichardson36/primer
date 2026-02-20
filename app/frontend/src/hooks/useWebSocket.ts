import { useState, useEffect, useRef, useCallback } from 'react'
import type { WsMessage } from '../types'

const WS_URL = 'ws://localhost:8000/ws'
const MIN_BACKOFF_MS = 1000
const MAX_BACKOFF_MS = 30000

interface UseWebSocketReturn {
  lastMessage: WsMessage | null
  readyState: number
  sendMessage: (data: string) => void
}

export function useWebSocket(onReconnect?: () => void): UseWebSocketReturn {
  const [lastMessage, setLastMessage] = useState<WsMessage | null>(null)
  const [readyState, setReadyState] = useState<number>(WebSocket.CONNECTING)
  const wsRef = useRef<WebSocket | null>(null)
  const backoffRef = useRef<number>(MIN_BACKOFF_MS)
  const reconnectTimerRef = useRef<ReturnType<typeof setTimeout> | null>(null)
  const unmountedRef = useRef<boolean>(false)

  const connect = useCallback(() => {
    if (unmountedRef.current) return

    const ws = new WebSocket(WS_URL)
    wsRef.current = ws

    ws.onopen = () => {
      if (unmountedRef.current) return
      setReadyState(WebSocket.OPEN)
      backoffRef.current = MIN_BACKOFF_MS
    }

    ws.onmessage = (event: MessageEvent) => {
      if (unmountedRef.current) return
      try {
        const parsed = JSON.parse(event.data as string) as WsMessage
        setLastMessage(parsed)
      } catch {
        // ignore malformed messages
      }
    }

    ws.onclose = () => {
      if (unmountedRef.current) return
      setReadyState(WebSocket.CLOSED)
      const delay = backoffRef.current
      backoffRef.current = Math.min(backoffRef.current * 2, MAX_BACKOFF_MS)
      reconnectTimerRef.current = setTimeout(() => {
        if (!unmountedRef.current) {
          onReconnect?.()
          connect()
        }
      }, delay)
    }

    ws.onerror = () => {
      ws.close()
    }

    setReadyState(WebSocket.CONNECTING)
  }, [onReconnect])

  useEffect(() => {
    unmountedRef.current = false
    connect()

    return () => {
      unmountedRef.current = true
      if (reconnectTimerRef.current !== null) {
        clearTimeout(reconnectTimerRef.current)
      }
      wsRef.current?.close()
    }
  }, [connect])

  const sendMessage = useCallback((data: string) => {
    if (wsRef.current && wsRef.current.readyState === WebSocket.OPEN) {
      wsRef.current.send(data)
    }
  }, [])

  return { lastMessage, readyState, sendMessage }
}
