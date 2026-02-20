import {
  useState,
  useRef,
  useEffect,
  useCallback,
  type KeyboardEvent,
} from 'react'
import type { Message } from '../../types'
import styles from './ChatPanel.module.css'

interface ChatPanelProps {
  messages: Message[]
  sessionId: string
  selectedNodeId: string | null
  onNewMessage: (msg: Message) => void
  onUpdateLastMessage: (id: string, content: string) => void
}

function MessageCard({ message }: { message: Message }) {
  const cardClass =
    message.role === 'user'
      ? `${styles.messageCard} ${styles.messageUser}`
      : message.role === 'llm'
        ? `${styles.messageCard} ${styles.messageLlm}`
        : `${styles.messageCard} ${styles.messageSystem}`

  return (
    <div className={cardClass}>
      <div className={styles.messageContent}>{message.content}</div>
    </div>
  )
}

function useVoiceRecognition(onTranscript: (text: string) => void) {
  const [isRecording, setIsRecording] = useState(false)
  const recognitionRef = useRef<SpeechRecognition | null>(null)
  const isAvailable =
    typeof window !== 'undefined' &&
    (window.SpeechRecognition !== undefined ||
      window.webkitSpeechRecognition !== undefined)

  const toggle = useCallback(() => {
    if (!isAvailable) return

    if (isRecording) {
      recognitionRef.current?.stop()
      setIsRecording(false)
      return
    }

    const Ctor = window.SpeechRecognition ?? window.webkitSpeechRecognition
    if (!Ctor) return

    const recognition = new Ctor()
    recognitionRef.current = recognition
    recognition.lang = 'en-US'
    recognition.interimResults = false

    recognition.onresult = (event: SpeechRecognitionEvent) => {
      const transcript = event.results[0]?.[0]?.transcript ?? ''
      if (transcript) onTranscript(transcript)
    }

    recognition.onend = () => {
      setIsRecording(false)
    }

    recognition.onerror = () => {
      setIsRecording(false)
    }

    recognition.start()
    setIsRecording(true)
  }, [isAvailable, isRecording, onTranscript])

  return { isAvailable, isRecording, toggle }
}

function VoiceButton({ onTranscript }: { onTranscript: (text: string) => void }) {
  const { isAvailable, isRecording, toggle } = useVoiceRecognition(onTranscript)

  if (!isAvailable) return null

  return (
    <button
      className={`${styles.voiceButton} ${isRecording ? styles.voiceButtonActive : ''}`}
      onClick={toggle}
      title={isRecording ? 'Stop recording' : 'Voice input'}
      aria-label={isRecording ? 'Stop recording' : 'Start voice input'}
      type="button"
    >
      {isRecording ? '\u23F9' : '\uD83C\uDFA4'}
    </button>
  )
}

export function ChatPanel({
  messages,
  sessionId,
  selectedNodeId,
  onNewMessage,
  onUpdateLastMessage,
}: ChatPanelProps) {
  const [inputText, setInputText] = useState('')
  const [isSending, setIsSending] = useState(false)
  const listRef = useRef<HTMLDivElement>(null)

  useEffect(() => {
    if (listRef.current) {
      listRef.current.scrollTop = listRef.current.scrollHeight
    }
  }, [messages])

  const sendMessage = useCallback(async () => {
    const text = inputText.trim()
    if (!text || isSending) return

    setInputText('')
    setIsSending(true)

    const userMsg: Message = {
      id: crypto.randomUUID(),
      role: 'user',
      content: text,
      created_at: new Date().toISOString(),
      referenced_node_ids: selectedNodeId ? [selectedNodeId] : [],
    }
    onNewMessage(userMsg)

    const llmMsgId = crypto.randomUUID()
    const llmMsg: Message = {
      id: llmMsgId,
      role: 'llm',
      content: '',
      created_at: new Date().toISOString(),
      referenced_node_ids: [],
    }
    onNewMessage(llmMsg)

    try {
      const payload: Record<string, unknown> = {
        message: text,
        session_id: sessionId,
      }
      if (selectedNodeId) payload['node_id'] = selectedNodeId

      const response = await fetch('/api/v0/chat', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload),
      })

      if (!response.ok || !response.body) {
        onUpdateLastMessage(llmMsgId, `Error: ${response.status}`)
        return
      }

      const reader = response.body.getReader()
      const decoder = new TextDecoder()
      let buffer = ''
      let accumulated = ''

      while (true) {
        const { done, value } = await reader.read()
        if (done) break

        buffer += decoder.decode(value, { stream: true })
        const lines = buffer.split('\n')
        buffer = lines.pop() ?? ''

        for (const line of lines) {
          if (line.startsWith('data: ')) {
            const rawData = line.slice(6).trim()
            if (rawData === '[DONE]') continue
            try {
              const parsed = JSON.parse(rawData) as Record<string, unknown>
              const content =
                typeof parsed['content'] === 'string' ? parsed['content'] : ''
              if (content) {
                accumulated += content
                onUpdateLastMessage(llmMsgId, accumulated)
              }
            } catch {
              // ignore parse errors
            }
          }
        }
      }
    } catch (err) {
      const msg = err instanceof Error ? err.message : 'Unknown error'
      onUpdateLastMessage(llmMsgId, `Error: ${msg}`)
    } finally {
      setIsSending(false)
    }
  }, [inputText, isSending, sessionId, selectedNodeId, onNewMessage, onUpdateLastMessage])

  const handleKeyDown = useCallback(
    (e: KeyboardEvent<HTMLTextAreaElement>) => {
      if (e.key === 'Enter' && !e.shiftKey) {
        e.preventDefault()
        void sendMessage()
      }
    },
    [sendMessage]
  )

  const handleVoiceTranscript = useCallback((text: string) => {
    setInputText((prev) => (prev ? `${prev} ${text}` : text))
  }, [])

  return (
    <div className={styles.panel}>
      <div className={styles.messageList} ref={listRef}>
        {messages.map((msg) => (
          <MessageCard key={msg.id} message={msg} />
        ))}
      </div>
      <div className={styles.inputRow}>
        <textarea
          className={styles.textarea}
          placeholder="Ask about a node, request a change..."
          value={inputText}
          onChange={(e) => setInputText(e.target.value)}
          onKeyDown={handleKeyDown}
          rows={1}
        />
        <VoiceButton onTranscript={handleVoiceTranscript} />
        <button
          className={styles.sendButton}
          onClick={() => void sendMessage()}
          disabled={!inputText.trim() || isSending}
          type="button"
        >
          Send
        </button>
      </div>
    </div>
  )
}
