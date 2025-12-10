import { useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { Link } from 'react-router-dom'
import {
  FileText,
  Search,
  Filter,
  ChevronRight,
  AlertCircle,
  CheckCircle,
  Clock,
  Loader2
} from 'lucide-react'
import { contractsApi } from '../services/api'
import clsx from 'clsx'
import { format } from 'date-fns'

const statusIcons: Record<string, any> = {
  completed: CheckCircle,
  processing: Loader2,
  uploaded: Clock,
  failed: AlertCircle,
}

const statusColors: Record<string, string> = {
  completed: 'text-green-500',
  processing: 'text-blue-500',
  uploaded: 'text-amber-500',
  failed: 'text-red-500',
}

export default function Contracts() {
  const [search, setSearch] = useState('')
  const [page, setPage] = useState(1)

  const { data, isLoading } = useQuery({
    queryKey: ['contracts', page, search],
    queryFn: () => contractsApi.list({ page, search: search || undefined }),
  })

  const contracts = data?.contracts || []
  const total = data?.total || 0
  const pageSize = data?.page_size || 20
  const totalPages = Math.ceil(total / pageSize)

  return (
    <div className="space-y-6 animate-fade-in">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h2 className="text-xl font-semibold text-gray-900">All Contracts</h2>
          <p className="text-sm text-gray-500">{total} contracts total</p>
        </div>

        <div className="flex items-center gap-3">
          {/* Search */}
          <div className="relative">
            <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-gray-400" />
            <input
              type="text"
              placeholder="Search contracts..."
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              className="pl-9 pr-4 py-2 border border-gray-200 rounded-xl text-sm focus:outline-none focus:ring-2 focus:ring-primary-500 focus:border-transparent w-64"
            />
          </div>

          {/* Filter button */}
          <button className="flex items-center gap-2 px-4 py-2 border border-gray-200 rounded-xl text-sm text-gray-600 hover:bg-gray-50">
            <Filter className="w-4 h-4" />
            Filter
          </button>

          {/* Upload link */}
          <Link
            to="/upload"
            className="px-4 py-2 bg-primary-500 text-white rounded-xl text-sm font-medium hover:bg-primary-600 transition-colors"
          >
            Upload New
          </Link>
        </div>
      </div>

      {/* Contracts List */}
      <div className="bg-white rounded-2xl shadow-sm border border-gray-100 overflow-hidden">
        {isLoading ? (
          <div className="p-8 text-center">
            <Loader2 className="w-8 h-8 animate-spin mx-auto text-primary-500" />
            <p className="mt-2 text-gray-500">Loading contracts...</p>
          </div>
        ) : contracts.length === 0 ? (
          <div className="p-8 text-center">
            <FileText className="w-12 h-12 mx-auto text-gray-300" />
            <p className="mt-2 text-gray-500">No contracts found</p>
            <Link
              to="/upload"
              className="mt-4 inline-block px-4 py-2 bg-primary-500 text-white rounded-xl text-sm font-medium hover:bg-primary-600"
            >
              Upload your first contract
            </Link>
          </div>
        ) : (
          <div className="divide-y divide-gray-100">
            {contracts.map((contract: any) => {
              const StatusIcon = statusIcons[contract.status] || Clock
              return (
                <Link
                  key={contract.id}
                  to={`/contracts/${contract.id}`}
                  className="flex items-center p-4 hover:bg-gray-50 transition-colors"
                >
                  <div className="flex-shrink-0 w-10 h-10 bg-gray-100 rounded-xl flex items-center justify-center">
                    <FileText className="w-5 h-5 text-gray-500" />
                  </div>

                  <div className="ml-4 flex-1 min-w-0">
                    <div className="flex items-center gap-2">
                      <h3 className="font-medium text-gray-900 truncate">
                        {contract.title || contract.filename}
                      </h3>
                      <span className="flex-shrink-0 px-2 py-0.5 text-xs font-medium bg-gray-100 text-gray-600 rounded-full">
                        {contract.contract_type}
                      </span>
                    </div>
                    <div className="flex items-center gap-4 mt-1 text-sm text-gray-500">
                      {contract.parties?.length > 0 && (
                        <span>{contract.parties.length} parties</span>
                      )}
                      <span>
                        {format(new Date(contract.uploaded_at), 'MMM d, yyyy')}
                      </span>
                    </div>
                  </div>

                  <div className="flex items-center gap-4 ml-4">
                    <div className={clsx(
                      "flex items-center gap-1.5",
                      statusColors[contract.status]
                    )}>
                      <StatusIcon className={clsx(
                        "w-4 h-4",
                        contract.status === 'processing' && "animate-spin"
                      )} />
                      <span className="text-sm font-medium capitalize">
                        {contract.status}
                      </span>
                    </div>
                    <ChevronRight className="w-5 h-5 text-gray-300" />
                  </div>
                </Link>
              )
            })}
          </div>
        )}

        {/* Pagination */}
        {totalPages > 1 && (
          <div className="flex items-center justify-between px-4 py-3 border-t border-gray-100">
            <p className="text-sm text-gray-500">
              Showing {(page - 1) * pageSize + 1} to {Math.min(page * pageSize, total)} of {total}
            </p>
            <div className="flex gap-2">
              <button
                onClick={() => setPage(p => Math.max(1, p - 1))}
                disabled={page === 1}
                className="px-3 py-1.5 text-sm border border-gray-200 rounded-lg disabled:opacity-50 disabled:cursor-not-allowed hover:bg-gray-50"
              >
                Previous
              </button>
              <button
                onClick={() => setPage(p => Math.min(totalPages, p + 1))}
                disabled={page === totalPages}
                className="px-3 py-1.5 text-sm border border-gray-200 rounded-lg disabled:opacity-50 disabled:cursor-not-allowed hover:bg-gray-50"
              >
                Next
              </button>
            </div>
          </div>
        )}
      </div>
    </div>
  )
}
