import { useState, useRef, useEffect } from 'react'
import { useSearchParams } from 'react-router-dom'
import { useQuery, useMutation } from '@tanstack/react-query'
import {
  Send,
  Loader2,
  FileText,
  Sparkles,
  X,
  ChevronDown
} from 'lucide-react'
import { chatApi, contractsApi, ChatResponse } from '../services/api'
import clsx from 'clsx'
import ReactMarkdown from 'react-markdown'

interface Message {
  role: 'user' | 'assistant'
  content: string
  sources?: ChatResponse['sources']
}

export default function Chat() {
  const [searchParams] = useSearchParams()
  const initialContractId = searchParams.get('contract')

  const [messages, setMessages] = useState<Message[]>([])
  const [input, setInput] = useState('')
  const [conversationId, setConversationId] = useState<string | null>(null)
  const [selectedContracts, setSelectedContracts] = useState<string[]>(
    initialContractId ? [initialContractId] : []
  )
  const [showContractPicker, setShowContractPicker] = useState(false)
  const [suggestedQuestions, setSuggestedQuestions] = useState<string[]>([])

  const messagesEndRef = useRef<HTMLDivElement>(null)

  const { data: contractsData } = useQuery({
    queryKey: ['contracts-list'],
    queryFn: () => contractsApi.list({ page_size: 100 }),
  })

  const contracts = contractsData?.contracts || []

  const chatMutation = useMutation({
    mutationFn: (message: string) =>
      chatApi.send(message, selectedContracts.length > 0 ? selectedContracts : undefined, conversationId || undefined),
    onSuccess: (response) => {
      setConversationId(response.conversation_id)
      setMessages(prev => [...prev, {
        role: 'assistant',
        content: response.message.content,
        sources: response.sources,
      }])
      setSuggestedQuestions(response.suggested_questions || [])
    },
  })

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' })
  }

  useEffect(() => {
    scrollToBottom()
  }, [messages])

  const handleSend = () => {
    if (!input.trim() || chatMutation.isPending) return

    setMessages(prev => [...prev, { role: 'user', content: input }])
    chatMutation.mutate(input)
    setInput('')
  }

  const handleKeyPress = (e: React.KeyboardEvent) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault()
      handleSend()
    }
  }

  const handleSuggestedQuestion = (question: string) => {
    setInput(question)
  }

  const getContractName = (id: string) => {
    const contract = contracts.find((c: any) => c.id === id)
    return contract?.title || contract?.filename || id
  }

  return (
    <div className="flex flex-col h-[calc(100vh-8rem)] animate-fade-in">
      {/* Contract Selector */}
      <div className="flex-shrink-0 mb-4">
        <div className="flex items-center gap-2 flex-wrap">
          <span className="text-sm text-gray-500">Chatting with:</span>
          {selectedContracts.length === 0 ? (
            <span className="text-sm text-primary-500">All contracts</span>
          ) : (
            selectedContracts.map(id => (
              <span
                key={id}
                className="inline-flex items-center gap-1 px-2 py-1 bg-primary-50 text-primary-700 rounded-lg text-sm"
              >
                <FileText className="w-3 h-3" />
                {getContractName(id)}
                <button
                  onClick={() => setSelectedContracts(prev => prev.filter(c => c !== id))}
                  className="hover:text-primary-900"
                >
                  <X className="w-3 h-3" />
                </button>
              </span>
            ))
          )}
          <div className="relative">
            <button
              onClick={() => setShowContractPicker(!showContractPicker)}
              className="px-2 py-1 text-sm text-gray-500 hover:text-gray-700 hover:bg-gray-100 rounded-lg"
            >
              + Add contract
            </button>
            {showContractPicker && (
              <div className="absolute top-full left-0 mt-1 w-64 bg-white rounded-xl shadow-lg border border-gray-200 z-10 max-h-64 overflow-auto">
                {contracts.map((contract: any) => (
                  <button
                    key={contract.id}
                    onClick={() => {
                      if (!selectedContracts.includes(contract.id)) {
                        setSelectedContracts(prev => [...prev, contract.id])
                      }
                      setShowContractPicker(false)
                    }}
                    className="w-full px-4 py-2 text-left text-sm hover:bg-gray-50 flex items-center gap-2"
                    disabled={selectedContracts.includes(contract.id)}
                  >
                    <FileText className="w-4 h-4 text-gray-400" />
                    <span className="truncate">
                      {contract.title || contract.filename}
                    </span>
                  </button>
                ))}
              </div>
            )}
          </div>
        </div>
      </div>

      {/* Messages */}
      <div className="flex-1 overflow-auto bg-white rounded-2xl shadow-sm border border-gray-100 p-4">
        {messages.length === 0 ? (
          <div className="h-full flex flex-col items-center justify-center text-center">
            <div className="w-16 h-16 bg-primary-100 rounded-2xl flex items-center justify-center mb-4">
              <Sparkles className="w-8 h-8 text-primary-500" />
            </div>
            <h3 className="text-lg font-semibold text-gray-900">
              Chat with your contracts
            </h3>
            <p className="text-gray-500 mt-2 max-w-md">
              Ask questions about your contracts and get AI-powered answers with source references.
            </p>
            <div className="mt-6 flex flex-wrap gap-2 justify-center max-w-lg">
              {[
                "What are the key terms in my contracts?",
                "Show me contracts expiring soon",
                "What are my payment obligations?",
                "Summarize the termination clauses"
              ].map((q, i) => (
                <button
                  key={i}
                  onClick={() => handleSuggestedQuestion(q)}
                  className="px-3 py-1.5 text-sm bg-gray-100 hover:bg-gray-200 rounded-lg text-gray-600 transition-colors"
                >
                  {q}
                </button>
              ))}
            </div>
          </div>
        ) : (
          <div className="space-y-4">
            {messages.map((message, i) => (
              <div
                key={i}
                className={clsx(
                  "flex",
                  message.role === 'user' ? 'justify-end' : 'justify-start'
                )}
              >
                <div
                  className={clsx(
                    "max-w-[80%] rounded-2xl px-4 py-3",
                    message.role === 'user'
                      ? 'bg-primary-500 text-white'
                      : 'bg-gray-100 text-gray-900'
                  )}
                >
                  {message.role === 'assistant' ? (
                    <div className="prose prose-sm max-w-none">
                      <ReactMarkdown>{message.content}</ReactMarkdown>
                    </div>
                  ) : (
                    <p>{message.content}</p>
                  )}

                  {/* Sources */}
                  {message.sources && message.sources.length > 0 && (
                    <div className="mt-3 pt-3 border-t border-gray-200">
                      <p className="text-xs text-gray-500 mb-2">Sources:</p>
                      <div className="space-y-2">
                        {message.sources.slice(0, 3).map((source, j) => (
                          <div
                            key={j}
                            className="text-xs bg-white rounded-lg p-2"
                          >
                            <div className="flex items-center gap-1 text-primary-600 font-medium">
                              <FileText className="w-3 h-3" />
                              {source.contract_title || source.filename}
                            </div>
                            <p className="text-gray-500 mt-1 line-clamp-2">
                              {source.content_snippet}
                            </p>
                          </div>
                        ))}
                      </div>
                    </div>
                  )}
                </div>
              </div>
            ))}

            {chatMutation.isPending && (
              <div className="flex justify-start">
                <div className="bg-gray-100 rounded-2xl px-4 py-3">
                  <Loader2 className="w-5 h-5 animate-spin text-gray-400" />
                </div>
              </div>
            )}

            <div ref={messagesEndRef} />
          </div>
        )}
      </div>

      {/* Suggested Questions */}
      {suggestedQuestions.length > 0 && (
        <div className="flex-shrink-0 mt-3">
          <div className="flex items-center gap-2 overflow-x-auto pb-2">
            <span className="text-xs text-gray-500 flex-shrink-0">Suggested:</span>
            {suggestedQuestions.slice(0, 4).map((q, i) => (
              <button
                key={i}
                onClick={() => handleSuggestedQuestion(q)}
                className="flex-shrink-0 px-3 py-1.5 text-xs bg-white border border-gray-200 hover:bg-gray-50 rounded-lg text-gray-600 transition-colors"
              >
                {q}
              </button>
            ))}
          </div>
        </div>
      )}

      {/* Input */}
      <div className="flex-shrink-0 mt-4">
        <div className="flex items-end gap-3 bg-white rounded-2xl shadow-sm border border-gray-200 p-3">
          <textarea
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyPress={handleKeyPress}
            placeholder="Ask a question about your contracts..."
            className="flex-1 resize-none border-0 focus:ring-0 text-sm max-h-32"
            rows={1}
          />
          <button
            onClick={handleSend}
            disabled={!input.trim() || chatMutation.isPending}
            className={clsx(
              "p-2.5 rounded-xl transition-colors",
              input.trim() && !chatMutation.isPending
                ? 'bg-primary-500 text-white hover:bg-primary-600'
                : 'bg-gray-100 text-gray-400'
            )}
          >
            {chatMutation.isPending ? (
              <Loader2 className="w-5 h-5 animate-spin" />
            ) : (
              <Send className="w-5 h-5" />
            )}
          </button>
        </div>
      </div>
    </div>
  )
}
