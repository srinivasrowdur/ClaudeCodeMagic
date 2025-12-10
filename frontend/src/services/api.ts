import axios from 'axios'

const api = axios.create({
  baseURL: '/api',
  headers: {
    'Content-Type': 'application/json',
  },
})

// Contract types
export interface Contract {
  id: string
  filename: string
  original_filename: string
  file_type: string
  file_size: number
  title?: string
  contract_type: string
  status: string
  parties: ContractParty[]
  summary?: string
  key_points: string[]
  risk_assessment?: RiskAssessment
  uploaded_at: string
  processed_at?: string
}

export interface ContractParty {
  name: string
  role: string
  address?: string
  contact_email?: string
}

export interface RiskAssessment {
  overall_risk_level: string
  risk_score: number
  risk_factors: RiskFactor[]
  recommendations: string[]
}

export interface RiskFactor {
  category: string
  description: string
  severity: string
  mitigation: string
}

export interface DashboardStats {
  total_contracts: number
  active_contracts: number
  total_value: number
  currency: string
  contracts_by_type: { type: string; count: number; percentage: number }[]
  contracts_by_status: { status: string; count: number; percentage: number }[]
  risk_distribution: {
    low: number
    medium: number
    high: number
    unassessed: number
  }
  expiring_soon: number
  recently_added: number
  avg_contract_value: number
  total_parties: number
}

export interface ChatMessage {
  role: 'user' | 'assistant'
  content: string
  timestamp: string
}

export interface ChatResponse {
  conversation_id: string
  message: ChatMessage
  sources: SourceReference[]
  suggested_questions: string[]
}

export interface SourceReference {
  contract_id: string
  contract_title?: string
  filename: string
  content_snippet: string
  relevance_score: number
}

// API functions
export const contractsApi = {
  list: async (params?: { page?: number; search?: string; status?: string }) => {
    const response = await api.get('/contracts', { params })
    return response.data
  },

  get: async (id: string) => {
    const response = await api.get(`/contracts/${id}`)
    return response.data as Contract
  },

  upload: async (file: File) => {
    const formData = new FormData()
    formData.append('file', file)
    const response = await api.post('/contracts/upload', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    })
    return response.data
  },

  delete: async (id: string) => {
    const response = await api.delete(`/contracts/${id}`)
    return response.data
  },

  search: async (query: string) => {
    const response = await api.get('/contracts/search', { params: { query } })
    return response.data
  },

  getText: async (id: string) => {
    const response = await api.get(`/contracts/${id}/text`)
    return response.data
  },

  getGraph: async (id: string) => {
    const response = await api.get(`/graph/contract/${id}`)
    return response.data
  },
}

export const chatApi = {
  send: async (message: string, contractIds?: string[], conversationId?: string) => {
    const response = await api.post('/chat', {
      message,
      contract_ids: contractIds,
      conversation_id: conversationId,
      include_sources: true,
    })
    return response.data as ChatResponse
  },

  getConversation: async (id: string) => {
    const response = await api.get(`/chat/conversations/${id}`)
    return response.data
  },

  listConversations: async () => {
    const response = await api.get('/chat/conversations')
    return response.data
  },
}

export const dashboardApi = {
  get: async () => {
    const response = await api.get('/dashboard')
    return response.data
  },

  getStats: async () => {
    const response = await api.get('/dashboard/stats')
    return response.data as DashboardStats
  },

  getAlerts: async () => {
    const response = await api.get('/dashboard/alerts')
    return response.data
  },
}

export default api
