// Dashboard Component
import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  DocumentTextIcon,
  ExclamationTriangleIcon,
  ClockIcon,
  CheckCircleIcon,
  ArrowTrendingUpIcon,
  CalendarDaysIcon,
} from '@heroicons/react/24/outline';
import { PieChart, Pie, Cell, BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer, Legend } from 'recharts';
import { dashboardApi } from '@/services/api';
import type { DashboardResponse, DocumentStatus } from '@/types';
import { format, differenceInDays } from 'date-fns';

const statusColors: Record<DocumentStatus, string> = {
  active: '#059669',
  upcoming: '#0891b2',
  warning: '#d97706',
  critical: '#dc2626',
  expired: '#6b7280',
};

const statusLabels: Record<DocumentStatus, string> = {
  active: 'Active',
  upcoming: 'Upcoming',
  warning: 'Warning',
  critical: 'Critical',
  expired: 'Expired',
};

export default function Dashboard() {
  const [data, setData] = useState<DashboardResponse | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  
  useEffect(() => {
    const fetchDashboard = async () => {
      try {
        const response = await dashboardApi.getOverview();
        setData(response);
      } catch (err) {
        setError(err instanceof Error ? err.message : 'Failed to load dashboard');
      } finally {
        setIsLoading(false);
      }
    };
    
    fetchDashboard();
  }, []);
  
  if (isLoading) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-primary-600"></div>
      </div>
    );
  }
  
  if (error) {
    return (
      <div className="bg-red-50 p-4 rounded-lg">
        <p className="text-red-800">{error}</p>
      </div>
    );
  }
  
  if (!data) return null;
  
  const { stats, by_type, upcoming_events, recent_expired } = data;
  
  // Prepare pie chart data
  const pieData = [
    { name: 'Active', value: stats.active_count, color: statusColors.active },
    { name: 'Upcoming', value: stats.upcoming_count, color: statusColors.upcoming },
    { name: 'Warning', value: stats.warning_count, color: statusColors.warning },
    { name: 'Critical', value: stats.critical_count, color: statusColors.critical },
    { name: 'Expired', value: stats.expired_count, color: statusColors.expired },
  ].filter(item => item.value > 0);
  
  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">Dashboard</h1>
          <p className="text-gray-500">Document status overview and alerts</p>
        </div>
        <Link to="/documents/new" className="btn btn-primary">
          <DocumentTextIcon className="h-5 w-5 mr-2" />
          Add Document
        </Link>
      </div>
      
      {/* Stats Cards */}
      <div className="grid grid-cols-1 gap-5 sm:grid-cols-2 lg:grid-cols-4">
        <StatCard
          title="Total Documents"
          value={stats.total_documents}
          icon={DocumentTextIcon}
          color="bg-primary-500"
        />
        <StatCard
          title="Expiring in 7 Days"
          value={stats.expiring_in_7_days}
          icon={ExclamationTriangleIcon}
          color="bg-red-500"
          alert={stats.expiring_in_7_days > 0}
        />
        <StatCard
          title="Expiring in 30 Days"
          value={stats.expiring_in_30_days}
          icon={ClockIcon}
          color="bg-amber-500"
        />
        <StatCard
          title="Active Documents"
          value={stats.active_count}
          icon={CheckCircleIcon}
          color="bg-emerald-500"
        />
      </div>
      
      {/* Charts Row */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        {/* Status Distribution */}
        <div className="card">
          <div className="card-header">
            <h3 className="text-lg font-medium text-gray-900">Status Distribution</h3>
          </div>
          <div className="card-body">
            <div className="h-64">
              <ResponsiveContainer width="100%" height="100%">
                <PieChart>
                  <Pie
                    data={pieData}
                    cx="50%"
                    cy="50%"
                    innerRadius={60}
                    outerRadius={80}
                    paddingAngle={2}
                    dataKey="value"
                    label={({ name, value }) => `${name}: ${value}`}
                  >
                    {pieData.map((entry, index) => (
                      <Cell key={`cell-${index}`} fill={entry.color} />
                    ))}
                  </Pie>
                  <Tooltip />
                  <Legend />
                </PieChart>
              </ResponsiveContainer>
            </div>
          </div>
        </div>
        
        {/* Documents by Type */}
        <div className="card">
          <div className="card-header">
            <h3 className="text-lg font-medium text-gray-900">Documents by Type</h3>
          </div>
          <div className="card-body">
            <div className="h-64">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={by_type} layout="vertical">
                  <XAxis type="number" />
                  <YAxis type="category" dataKey="document_type_code" width={60} />
                  <Tooltip />
                  <Bar dataKey="total" fill="#3b82f6" name="Total" />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </div>
        </div>
      </div>
      
      {/* Tables Row */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        {/* Upcoming Events */}
        <div className="card">
          <div className="card-header flex items-center justify-between">
            <h3 className="text-lg font-medium text-gray-900">Upcoming Events</h3>
            <CalendarDaysIcon className="h-5 w-5 text-gray-400" />
          </div>
          <div className="overflow-hidden">
            {upcoming_events.length === 0 ? (
              <div className="p-6 text-center text-gray-500">
                No upcoming events in the next 90 days
              </div>
            ) : (
              <ul className="divide-y divide-gray-200">
                {upcoming_events.slice(0, 5).map((event) => (
                  <li key={`${event.document_id}-${event.event_key}`} className="px-6 py-4">
                    <div className="flex items-center justify-between">
                      <div className="min-w-0 flex-1">
                        <Link
                          to={`/documents/${event.document_id}`}
                          className="text-sm font-medium text-gray-900 hover:text-primary-600"
                        >
                          {event.document_number}
                        </Link>
                        <p className="text-sm text-gray-500">
                          {event.event_label_en}
                        </p>
                      </div>
                      <div className="text-right">
                        <p className="text-sm font-medium text-gray-900">
                          {format(new Date(event.event_date), 'MMM d, yyyy')}
                        </p>
                        <p className={`text-sm ${
                          event.days_until <= 7 ? 'text-red-600' :
                          event.days_until <= 30 ? 'text-amber-600' :
                          'text-gray-500'
                        }`}>
                          {event.days_until} days left
                        </p>
                      </div>
                    </div>
                  </li>
                ))}
              </ul>
            )}
          </div>
        </div>
        
        {/* Recently Expired */}
        <div className="card">
          <div className="card-header flex items-center justify-between">
            <h3 className="text-lg font-medium text-gray-900">Recently Expired</h3>
            <ExclamationTriangleIcon className="h-5 w-5 text-red-400" />
          </div>
          <div className="overflow-hidden">
            {recent_expired.length === 0 ? (
              <div className="p-6 text-center text-gray-500">
                No recently expired documents
              </div>
            ) : (
              <ul className="divide-y divide-gray-200">
                {recent_expired.slice(0, 5).map((doc) => (
                  <li key={doc.id} className="px-6 py-4">
                    <div className="flex items-center justify-between">
                      <div className="min-w-0 flex-1">
                        <Link
                          to={`/documents/${doc.id}`}
                          className="text-sm font-medium text-gray-900 hover:text-primary-600"
                        >
                          {doc.document_number}
                        </Link>
                        <p className="text-sm text-gray-500">
                          {doc.document_type_name_en}
                        </p>
                      </div>
                      <div className="text-right">
                        <p className="text-sm text-red-600 font-medium">
                          Expired {doc.primary_expiry_date && Math.abs(differenceInDays(new Date(doc.primary_expiry_date), new Date()))} days ago
                        </p>
                        <span className="badge badge-expired">Expired</span>
                      </div>
                    </div>
                  </li>
                ))}
              </ul>
            )}
          </div>
        </div>
      </div>
      
      {/* Quick Stats by Type */}
      <div className="card">
        <div className="card-header">
          <h3 className="text-lg font-medium text-gray-900">Status by Document Type</h3>
        </div>
        <div className="overflow-x-auto">
          <table className="table">
            <thead>
              <tr>
                <th>Document Type</th>
                <th className="text-center">Total</th>
                <th className="text-center">Active</th>
                <th className="text-center">Upcoming</th>
                <th className="text-center">Warning</th>
                <th className="text-center">Critical</th>
                <th className="text-center">Expired</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-gray-200">
              {by_type.map((type) => (
                <tr key={type.document_type_id}>
                  <td>
                    <div className="flex items-center">
                      <div
                        className="h-3 w-3 rounded-full mr-3"
                        style={{ backgroundColor: type.document_type_color || '#3b82f6' }}
                      />
                      <span className="font-medium">{type.document_type_name_en}</span>
                      <span className="ml-2 text-gray-500">({type.document_type_code})</span>
                    </div>
                  </td>
                  <td className="text-center font-medium">{type.total}</td>
                  <td className="text-center">
                    <span className="text-emerald-600">{type.active}</span>
                  </td>
                  <td className="text-center">
                    <span className="text-cyan-600">{type.upcoming}</span>
                  </td>
                  <td className="text-center">
                    <span className="text-amber-600">{type.warning}</span>
                  </td>
                  <td className="text-center">
                    <span className="text-red-600">{type.critical}</span>
                  </td>
                  <td className="text-center">
                    <span className="text-gray-600">{type.expired}</span>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}

interface StatCardProps {
  title: string;
  value: number;
  icon: React.ComponentType<{ className?: string }>;
  color: string;
  alert?: boolean;
}

function StatCard({ title, value, icon: Icon, color, alert }: StatCardProps) {
  return (
    <div className={`card overflow-hidden ${alert ? 'ring-2 ring-red-500' : ''}`}>
      <div className="p-5">
        <div className="flex items-center">
          <div className={`flex-shrink-0 rounded-md p-3 ${color}`}>
            <Icon className="h-6 w-6 text-white" />
          </div>
          <div className="ml-5 w-0 flex-1">
            <dl>
              <dt className="text-sm font-medium text-gray-500 truncate">{title}</dt>
              <dd className="flex items-baseline">
                <div className="text-2xl font-semibold text-gray-900">{value}</div>
                {alert && (
                  <ArrowTrendingUpIcon className="ml-2 h-5 w-5 text-red-500" />
                )}
              </dd>
            </dl>
          </div>
        </div>
      </div>
    </div>
  );
}
