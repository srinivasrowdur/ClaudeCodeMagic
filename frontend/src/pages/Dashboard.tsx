import { useQuery } from '@tanstack/react-query'
import {
  FileText,
  TrendingUp,
  AlertTriangle,
  Clock,
  DollarSign,
  Users,
  ArrowUpRight,
  ArrowDownRight
} from 'lucide-react'
import { dashboardApi } from '../services/api'
import { PieChart, Pie, Cell, ResponsiveContainer, BarChart, Bar, XAxis, YAxis, Tooltip } from 'recharts'
import clsx from 'clsx'

const COLORS = ['#0ea5e9', '#22c55e', '#f59e0b', '#ef4444', '#8b5cf6']

export default function Dashboard() {
  const { data: dashboard, isLoading } = useQuery({
    queryKey: ['dashboard'],
    queryFn: dashboardApi.get,
  })

  if (isLoading) {
    return (
      <div className="animate-pulse space-y-6">
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
          {[...Array(4)].map((_, i) => (
            <div key={i} className="h-32 bg-white rounded-2xl" />
          ))}
        </div>
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          <div className="h-80 bg-white rounded-2xl" />
          <div className="h-80 bg-white rounded-2xl" />
        </div>
      </div>
    )
  }

  const stats = dashboard?.stats

  const statCards = [
    {
      title: 'Total Contracts',
      value: stats?.total_contracts || 0,
      icon: FileText,
      change: stats?.recently_added || 0,
      changeLabel: 'new this week',
      trend: 'up',
      color: 'bg-primary-500',
    },
    {
      title: 'Active Contracts',
      value: stats?.active_contracts || 0,
      icon: TrendingUp,
      change: Math.round((stats?.active_contracts / Math.max(stats?.total_contracts, 1)) * 100),
      changeLabel: '% of total',
      trend: 'up',
      color: 'bg-green-500',
    },
    {
      title: 'Total Value',
      value: `$${((stats?.total_value || 0) / 1000000).toFixed(1)}M`,
      icon: DollarSign,
      change: stats?.avg_contract_value ? `$${(stats.avg_contract_value / 1000).toFixed(0)}K avg` : 'N/A',
      changeLabel: '',
      trend: 'neutral',
      color: 'bg-purple-500',
    },
    {
      title: 'Expiring Soon',
      value: stats?.expiring_soon || 0,
      icon: Clock,
      change: 30,
      changeLabel: 'days window',
      trend: stats?.expiring_soon > 5 ? 'down' : 'up',
      color: 'bg-amber-500',
    },
  ]

  const riskData = stats?.risk_distribution ? [
    { name: 'Low', value: stats.risk_distribution.low, color: '#22c55e' },
    { name: 'Medium', value: stats.risk_distribution.medium, color: '#f59e0b' },
    { name: 'High', value: stats.risk_distribution.high, color: '#ef4444' },
    { name: 'Unassessed', value: stats.risk_distribution.unassessed, color: '#9ca3af' },
  ].filter(d => d.value > 0) : []

  const typeData = stats?.contracts_by_type?.slice(0, 6) || []

  return (
    <div className="space-y-6 animate-fade-in">
      {/* Stats Grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
        {statCards.map((stat) => (
          <div
            key={stat.title}
            className="bg-white rounded-2xl p-6 shadow-sm border border-gray-100 card-hover"
          >
            <div className="flex items-start justify-between">
              <div>
                <p className="text-sm text-gray-500">{stat.title}</p>
                <p className="text-2xl font-semibold mt-1">{stat.value}</p>
              </div>
              <div className={clsx("p-2.5 rounded-xl", stat.color)}>
                <stat.icon className="w-5 h-5 text-white" />
              </div>
            </div>
            <div className="flex items-center mt-4 text-sm">
              {stat.trend === 'up' && (
                <ArrowUpRight className="w-4 h-4 text-green-500 mr-1" />
              )}
              {stat.trend === 'down' && (
                <ArrowDownRight className="w-4 h-4 text-red-500 mr-1" />
              )}
              <span className={clsx(
                "font-medium",
                stat.trend === 'up' ? 'text-green-600' :
                stat.trend === 'down' ? 'text-red-600' : 'text-gray-600'
              )}>
                {stat.change}
              </span>
              <span className="text-gray-500 ml-1">{stat.changeLabel}</span>
            </div>
          </div>
        ))}
      </div>

      {/* Charts Row */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Risk Distribution */}
        <div className="bg-white rounded-2xl p-6 shadow-sm border border-gray-100">
          <h3 className="font-semibold text-gray-900 mb-4">Risk Distribution</h3>
          {riskData.length > 0 ? (
            <div className="flex items-center">
              <div className="w-1/2">
                <ResponsiveContainer width="100%" height={200}>
                  <PieChart>
                    <Pie
                      data={riskData}
                      cx="50%"
                      cy="50%"
                      innerRadius={50}
                      outerRadius={80}
                      paddingAngle={2}
                      dataKey="value"
                    >
                      {riskData.map((entry, index) => (
                        <Cell key={`cell-${index}`} fill={entry.color} />
                      ))}
                    </Pie>
                  </PieChart>
                </ResponsiveContainer>
              </div>
              <div className="w-1/2 space-y-3">
                {riskData.map((item) => (
                  <div key={item.name} className="flex items-center justify-between">
                    <div className="flex items-center">
                      <div
                        className="w-3 h-3 rounded-full mr-2"
                        style={{ backgroundColor: item.color }}
                      />
                      <span className="text-sm text-gray-600">{item.name}</span>
                    </div>
                    <span className="text-sm font-medium">{item.value}</span>
                  </div>
                ))}
              </div>
            </div>
          ) : (
            <div className="h-48 flex items-center justify-center text-gray-400">
              No risk data available
            </div>
          )}
        </div>

        {/* Contracts by Type */}
        <div className="bg-white rounded-2xl p-6 shadow-sm border border-gray-100">
          <h3 className="font-semibold text-gray-900 mb-4">Contracts by Type</h3>
          {typeData.length > 0 ? (
            <ResponsiveContainer width="100%" height={200}>
              <BarChart data={typeData} layout="vertical">
                <XAxis type="number" hide />
                <YAxis
                  type="category"
                  dataKey="type"
                  width={80}
                  tick={{ fontSize: 12 }}
                />
                <Tooltip />
                <Bar
                  dataKey="count"
                  fill="#0ea5e9"
                  radius={[0, 4, 4, 0]}
                />
              </BarChart>
            </ResponsiveContainer>
          ) : (
            <div className="h-48 flex items-center justify-center text-gray-400">
              No contract data available
            </div>
          )}
        </div>
      </div>

      {/* Alerts & Recent */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Alerts */}
        <div className="bg-white rounded-2xl p-6 shadow-sm border border-gray-100">
          <h3 className="font-semibold text-gray-900 mb-4">Alerts</h3>
          <div className="space-y-3">
            {dashboard?.alerts?.length > 0 ? (
              dashboard.alerts.map((alert: any, i: number) => (
                <div
                  key={i}
                  className={clsx(
                    "flex items-start p-3 rounded-xl",
                    alert.severity === 'critical' ? 'bg-red-50' :
                    alert.severity === 'warning' ? 'bg-amber-50' : 'bg-blue-50'
                  )}
                >
                  <AlertTriangle className={clsx(
                    "w-5 h-5 mr-3 flex-shrink-0",
                    alert.severity === 'critical' ? 'text-red-500' :
                    alert.severity === 'warning' ? 'text-amber-500' : 'text-blue-500'
                  )} />
                  <div>
                    <p className="font-medium text-sm">{alert.title}</p>
                    <p className="text-sm text-gray-600">{alert.message}</p>
                  </div>
                </div>
              ))
            ) : (
              <div className="text-center py-8 text-gray-400">
                No alerts at this time
              </div>
            )}
          </div>
        </div>

        {/* Recent Contracts */}
        <div className="bg-white rounded-2xl p-6 shadow-sm border border-gray-100">
          <h3 className="font-semibold text-gray-900 mb-4">Recent Contracts</h3>
          <div className="space-y-3">
            {dashboard?.recent_contracts?.length > 0 ? (
              dashboard.recent_contracts.map((contract: any) => (
                <a
                  key={contract.id}
                  href={`/contracts/${contract.id}`}
                  className="flex items-center justify-between p-3 rounded-xl hover:bg-gray-50 transition-colors"
                >
                  <div className="flex items-center">
                    <FileText className="w-5 h-5 text-gray-400 mr-3" />
                    <div>
                      <p className="font-medium text-sm">{contract.title || contract.filename}</p>
                      <p className="text-xs text-gray-500">{contract.contract_type}</p>
                    </div>
                  </div>
                  <span className={clsx(
                    "text-xs px-2 py-1 rounded-full",
                    contract.status === 'completed' ? 'bg-green-100 text-green-700' :
                    contract.status === 'processing' ? 'bg-blue-100 text-blue-700' :
                    'bg-gray-100 text-gray-700'
                  )}>
                    {contract.status}
                  </span>
                </a>
              ))
            ) : (
              <div className="text-center py-8 text-gray-400">
                No contracts yet. Upload one to get started!
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  )
}
