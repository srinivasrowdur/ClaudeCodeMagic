import { useParams, Link } from 'react-router-dom'
import { useQuery } from '@tanstack/react-query'
import {
  ArrowLeft,
  FileText,
  Users,
  AlertTriangle,
  Calendar,
  DollarSign,
  MessageSquare,
  Loader2,
  CheckCircle,
  XCircle
} from 'lucide-react'
import { contractsApi } from '../services/api'
import clsx from 'clsx'
import { format } from 'date-fns'

export default function ContractDetail() {
  const { id } = useParams<{ id: string }>()

  const { data: contract, isLoading, error } = useQuery({
    queryKey: ['contract', id],
    queryFn: () => contractsApi.get(id!),
    enabled: !!id,
  })

  if (isLoading) {
    return (
      <div className="flex items-center justify-center h-64">
        <Loader2 className="w-8 h-8 animate-spin text-primary-500" />
      </div>
    )
  }

  if (error || !contract) {
    return (
      <div className="text-center py-12">
        <XCircle className="w-12 h-12 mx-auto text-red-400" />
        <h2 className="mt-4 text-lg font-semibold">Contract not found</h2>
        <Link to="/contracts" className="mt-4 text-primary-500 hover:underline">
          Back to contracts
        </Link>
      </div>
    )
  }

  const riskLevel = contract.risk_assessment?.overall_risk_level || 'unknown'
  const riskColors: Record<string, string> = {
    low: 'bg-green-100 text-green-700',
    medium: 'bg-amber-100 text-amber-700',
    high: 'bg-red-100 text-red-700',
    unknown: 'bg-gray-100 text-gray-700',
  }

  return (
    <div className="space-y-6 animate-fade-in">
      {/* Header */}
      <div className="flex items-start justify-between">
        <div className="flex items-start gap-4">
          <Link
            to="/contracts"
            className="p-2 hover:bg-gray-100 rounded-lg transition-colors"
          >
            <ArrowLeft className="w-5 h-5" />
          </Link>
          <div>
            <h1 className="text-2xl font-semibold text-gray-900">
              {contract.title || contract.filename}
            </h1>
            <div className="flex items-center gap-3 mt-2">
              <span className="px-2.5 py-1 text-xs font-medium bg-gray-100 text-gray-600 rounded-full">
                {contract.contract_type}
              </span>
              <span className={clsx(
                "px-2.5 py-1 text-xs font-medium rounded-full capitalize",
                contract.status === 'completed' ? 'bg-green-100 text-green-700' :
                contract.status === 'processing' ? 'bg-blue-100 text-blue-700' :
                contract.status === 'failed' ? 'bg-red-100 text-red-700' :
                'bg-gray-100 text-gray-700'
              )}>
                {contract.status}
              </span>
              <span className={clsx(
                "px-2.5 py-1 text-xs font-medium rounded-full capitalize",
                riskColors[riskLevel]
              )}>
                {riskLevel} risk
              </span>
            </div>
          </div>
        </div>

        <Link
          to={`/chat?contract=${id}`}
          className="flex items-center gap-2 px-4 py-2 bg-primary-500 text-white rounded-xl text-sm font-medium hover:bg-primary-600 transition-colors"
        >
          <MessageSquare className="w-4 h-4" />
          Chat with Contract
        </Link>
      </div>

      {/* Content Grid */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Main Content */}
        <div className="lg:col-span-2 space-y-6">
          {/* Summary */}
          <div className="bg-white rounded-2xl p-6 shadow-sm border border-gray-100">
            <h2 className="font-semibold text-gray-900 mb-4">Summary</h2>
            <p className="text-gray-600 leading-relaxed">
              {contract.summary || 'No summary available. Processing may still be in progress.'}
            </p>

            {contract.key_points?.length > 0 && (
              <div className="mt-6">
                <h3 className="text-sm font-medium text-gray-900 mb-3">Key Points</h3>
                <ul className="space-y-2">
                  {contract.key_points.map((point: string, i: number) => (
                    <li key={i} className="flex items-start gap-2">
                      <CheckCircle className="w-4 h-4 text-green-500 mt-0.5 flex-shrink-0" />
                      <span className="text-sm text-gray-600">{point}</span>
                    </li>
                  ))}
                </ul>
              </div>
            )}
          </div>

          {/* Parties */}
          {contract.parties?.length > 0 && (
            <div className="bg-white rounded-2xl p-6 shadow-sm border border-gray-100">
              <h2 className="font-semibold text-gray-900 mb-4 flex items-center gap-2">
                <Users className="w-5 h-5 text-gray-400" />
                Parties
              </h2>
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                {contract.parties.map((party: any, i: number) => (
                  <div key={i} className="p-4 bg-gray-50 rounded-xl">
                    <p className="font-medium text-gray-900">{party.name}</p>
                    <p className="text-sm text-gray-500 capitalize">{party.role}</p>
                    {party.address && (
                      <p className="text-sm text-gray-500 mt-2">{party.address}</p>
                    )}
                    {party.contact_email && (
                      <p className="text-sm text-primary-500 mt-1">{party.contact_email}</p>
                    )}
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* Risk Assessment */}
          {contract.risk_assessment && (
            <div className="bg-white rounded-2xl p-6 shadow-sm border border-gray-100">
              <h2 className="font-semibold text-gray-900 mb-4 flex items-center gap-2">
                <AlertTriangle className="w-5 h-5 text-gray-400" />
                Risk Assessment
              </h2>

              <div className="flex items-center gap-4 mb-6">
                <div className={clsx(
                  "px-4 py-2 rounded-xl text-sm font-medium capitalize",
                  riskColors[riskLevel]
                )}>
                  {riskLevel} Risk
                </div>
                {contract.risk_assessment.risk_score !== undefined && (
                  <div className="text-sm text-gray-500">
                    Score: {contract.risk_assessment.risk_score}/100
                  </div>
                )}
              </div>

              {contract.risk_assessment.risk_factors?.length > 0 && (
                <div className="space-y-3">
                  {contract.risk_assessment.risk_factors.map((factor: any, i: number) => (
                    <div key={i} className="p-3 bg-gray-50 rounded-xl">
                      <div className="flex items-center justify-between mb-1">
                        <span className="font-medium text-sm">{factor.category}</span>
                        <span className={clsx(
                          "text-xs px-2 py-0.5 rounded-full capitalize",
                          factor.severity === 'high' ? 'bg-red-100 text-red-700' :
                          factor.severity === 'medium' ? 'bg-amber-100 text-amber-700' :
                          'bg-green-100 text-green-700'
                        )}>
                          {factor.severity}
                        </span>
                      </div>
                      <p className="text-sm text-gray-600">{factor.description}</p>
                      {factor.mitigation && (
                        <p className="text-sm text-primary-600 mt-1">
                          Mitigation: {factor.mitigation}
                        </p>
                      )}
                    </div>
                  ))}
                </div>
              )}

              {contract.risk_assessment.recommendations?.length > 0 && (
                <div className="mt-6">
                  <h3 className="text-sm font-medium text-gray-900 mb-3">Recommendations</h3>
                  <ul className="space-y-2">
                    {contract.risk_assessment.recommendations.map((rec: string, i: number) => (
                      <li key={i} className="flex items-start gap-2 text-sm text-gray-600">
                        <span className="text-primary-500">•</span>
                        {rec}
                      </li>
                    ))}
                  </ul>
                </div>
              )}
            </div>
          )}
        </div>

        {/* Sidebar */}
        <div className="space-y-6">
          {/* File Info */}
          <div className="bg-white rounded-2xl p-6 shadow-sm border border-gray-100">
            <h2 className="font-semibold text-gray-900 mb-4">File Information</h2>
            <dl className="space-y-3">
              <div>
                <dt className="text-xs text-gray-500 uppercase tracking-wider">Filename</dt>
                <dd className="mt-1 text-sm text-gray-900">{contract.original_filename}</dd>
              </div>
              <div>
                <dt className="text-xs text-gray-500 uppercase tracking-wider">File Type</dt>
                <dd className="mt-1 text-sm text-gray-900 uppercase">{contract.file_type}</dd>
              </div>
              <div>
                <dt className="text-xs text-gray-500 uppercase tracking-wider">File Size</dt>
                <dd className="mt-1 text-sm text-gray-900">
                  {(contract.file_size / 1024).toFixed(1)} KB
                </dd>
              </div>
              <div>
                <dt className="text-xs text-gray-500 uppercase tracking-wider">Uploaded</dt>
                <dd className="mt-1 text-sm text-gray-900">
                  {format(new Date(contract.uploaded_at), 'MMM d, yyyy h:mm a')}
                </dd>
              </div>
              {contract.processed_at && (
                <div>
                  <dt className="text-xs text-gray-500 uppercase tracking-wider">Processed</dt>
                  <dd className="mt-1 text-sm text-gray-900">
                    {format(new Date(contract.processed_at), 'MMM d, yyyy h:mm a')}
                  </dd>
                </div>
              )}
            </dl>
          </div>

          {/* Quick Stats */}
          <div className="bg-white rounded-2xl p-6 shadow-sm border border-gray-100">
            <h2 className="font-semibold text-gray-900 mb-4">Quick Stats</h2>
            <div className="grid grid-cols-2 gap-4">
              <div className="text-center p-3 bg-gray-50 rounded-xl">
                <div className="text-2xl font-semibold text-gray-900">
                  {contract.parties?.length || 0}
                </div>
                <div className="text-xs text-gray-500">Parties</div>
              </div>
              <div className="text-center p-3 bg-gray-50 rounded-xl">
                <div className="text-2xl font-semibold text-gray-900">
                  {contract.clauses?.length || 0}
                </div>
                <div className="text-xs text-gray-500">Clauses</div>
              </div>
              <div className="text-center p-3 bg-gray-50 rounded-xl">
                <div className="text-2xl font-semibold text-gray-900">
                  {contract.obligations?.length || 0}
                </div>
                <div className="text-xs text-gray-500">Obligations</div>
              </div>
              <div className="text-center p-3 bg-gray-50 rounded-xl">
                <div className="text-2xl font-semibold text-gray-900">
                  {contract.key_points?.length || 0}
                </div>
                <div className="text-xs text-gray-500">Key Points</div>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  )
}
