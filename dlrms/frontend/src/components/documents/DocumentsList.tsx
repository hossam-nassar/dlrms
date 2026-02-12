// Documents List Component
import { useEffect, useState } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import {
  PlusIcon,
  MagnifyingGlassIcon,
  FunnelIcon,
  ArrowPathIcon,
  DocumentTextIcon,
  EyeIcon,
  PencilSquareIcon,
  ChevronLeftIcon,
  ChevronRightIcon,
  XMarkIcon,
  ArrowDownTrayIcon,
} from '@heroicons/react/24/outline';
import { useDocumentsStore } from '@/stores/documentsStore';
import { useAuthStore } from '@/stores/authStore';
import { exportApi } from '@/services/api';
import toast from 'react-hot-toast';
import { format } from 'date-fns';

const statusConfig = {
  active: { label: 'Active', labelAr: 'نشط', class: 'badge-active' },
  upcoming: { label: 'Upcoming', labelAr: 'قادم', class: 'badge-upcoming' },
  warning: { label: 'Warning', labelAr: 'تحذير', class: 'badge-warning' },
  critical: { label: 'Critical', labelAr: 'حرج', class: 'badge-critical' },
  expired: { label: 'Expired', labelAr: 'منتهي', class: 'badge-expired' },
};

export default function DocumentsList() {
  const [searchParams, setSearchParams] = useSearchParams();
  const [showFilters, setShowFilters] = useState(false);
  const [searchQuery, setSearchQuery] = useState(searchParams.get('q') || '');
  const [selectedType, setSelectedType] = useState(searchParams.get('type') || '');
  const [selectedStatus, setSelectedStatus] = useState(searchParams.get('status') || '');
  const [exporting, setExporting] = useState(false);

  const {
    documents,
    documentTypes,
    loading,
    pagination,
    fetchDocuments,
    fetchDocumentTypes,
  } = useDocumentsStore();

  const { hasPermission } = useAuthStore();
  const canCreate = hasPermission('documents:create');
  const canEdit = hasPermission('documents:update');

  useEffect(() => {
    fetchDocumentTypes();
  }, [fetchDocumentTypes]);

  useEffect(() => {
    const params: Record<string, string> = {};
    if (searchQuery) params.q = searchQuery;
    if (selectedType) params.type = selectedType;
    if (selectedStatus) params.status = selectedStatus;
    if (searchParams.get('page')) params.page = searchParams.get('page') || '1';
    
    fetchDocuments({
      search: searchQuery || undefined,
      document_type_id: selectedType ? parseInt(selectedType) : undefined,
      status: selectedStatus || undefined,
      page: parseInt(searchParams.get('page') || '1'),
      per_page: 20,
    });
  }, [searchQuery, selectedType, selectedStatus, searchParams, fetchDocuments]);

  const handleSearch = (e: React.FormEvent) => {
    e.preventDefault();
    const params = new URLSearchParams(searchParams);
    if (searchQuery) {
      params.set('q', searchQuery);
    } else {
      params.delete('q');
    }
    params.set('page', '1');
    setSearchParams(params);
  };

  const handleFilterChange = (key: string, value: string) => {
    const params = new URLSearchParams(searchParams);
    if (value) {
      params.set(key, value);
    } else {
      params.delete(key);
    }
    params.set('page', '1');
    setSearchParams(params);
    
    if (key === 'type') setSelectedType(value);
    if (key === 'status') setSelectedStatus(value);
  };

  const clearFilters = () => {
    setSearchQuery('');
    setSelectedType('');
    setSelectedStatus('');
    setSearchParams({});
  };

  const goToPage = (page: number) => {
    const params = new URLSearchParams(searchParams);
    params.set('page', page.toString());
    setSearchParams(params);
  };

  const handleExport = async (format: 'xlsx' | 'csv') => {
    setExporting(true);
    try {
      const blob = await exportApi.exportDocuments(format, {
        search: searchQuery || undefined,
        document_type_id: selectedType ? parseInt(selectedType) : undefined,
        status: selectedStatus || undefined,
      });
      
      const url = window.URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `documents_export.${format}`;
      document.body.appendChild(a);
      a.click();
      window.URL.revokeObjectURL(url);
      document.body.removeChild(a);
      
      toast.success(`Exported to ${format.toUpperCase()}`);
    } catch {
      toast.error('Export failed');
    } finally {
      setExporting(false);
    }
  };

  const hasActiveFilters = searchQuery || selectedType || selectedStatus;

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="sm:flex sm:items-center sm:justify-between">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">Documents</h1>
          <p className="mt-1 text-sm text-gray-500">
            Manage and track all your corporate documents
          </p>
        </div>
        <div className="mt-4 sm:mt-0 flex gap-3">
          <div className="relative">
            <button
              onClick={() => document.getElementById('export-menu')?.classList.toggle('hidden')}
              className="btn-secondary inline-flex items-center"
              disabled={exporting}
            >
              <ArrowDownTrayIcon className="h-5 w-5 mr-2" />
              Export
            </button>
            <div
              id="export-menu"
              className="hidden absolute right-0 mt-2 w-40 bg-white rounded-md shadow-lg ring-1 ring-black ring-opacity-5 z-10"
            >
              <button
                onClick={() => handleExport('xlsx')}
                className="block w-full text-left px-4 py-2 text-sm text-gray-700 hover:bg-gray-100"
              >
                Export as Excel
              </button>
              <button
                onClick={() => handleExport('csv')}
                className="block w-full text-left px-4 py-2 text-sm text-gray-700 hover:bg-gray-100"
              >
                Export as CSV
              </button>
            </div>
          </div>
          {canCreate && (
            <Link to="/documents/new" className="btn-primary inline-flex items-center">
              <PlusIcon className="h-5 w-5 mr-2" />
              New Document
            </Link>
          )}
        </div>
      </div>

      {/* Search and Filters */}
      <div className="card">
        <div className="card-body">
          <div className="flex flex-col sm:flex-row gap-4">
            {/* Search */}
            <form onSubmit={handleSearch} className="flex-1">
              <div className="relative">
                <MagnifyingGlassIcon className="absolute left-3 top-1/2 -translate-y-1/2 h-5 w-5 text-gray-400" />
                <input
                  type="search"
                  value={searchQuery}
                  onChange={(e) => setSearchQuery(e.target.value)}
                  placeholder="Search documents by reference, entity name..."
                  className="input pl-10 w-full"
                />
              </div>
            </form>
            
            {/* Filter Toggle */}
            <button
              onClick={() => setShowFilters(!showFilters)}
              className={`btn-secondary inline-flex items-center ${showFilters ? 'bg-gray-100' : ''}`}
            >
              <FunnelIcon className="h-5 w-5 mr-2" />
              Filters
              {hasActiveFilters && (
                <span className="ml-2 bg-primary-600 text-white text-xs rounded-full h-5 w-5 flex items-center justify-center">
                  !
                </span>
              )}
            </button>
            
            {/* Refresh */}
            <button
              onClick={() => fetchDocuments({ page: 1, per_page: 20 })}
              className="btn-secondary inline-flex items-center"
              disabled={loading}
            >
              <ArrowPathIcon className={`h-5 w-5 ${loading ? 'animate-spin' : ''}`} />
            </button>
          </div>
          
          {/* Filter Panel */}
          {showFilters && (
            <div className="mt-4 pt-4 border-t border-gray-200">
              <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
                {/* Document Type Filter */}
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">
                    Document Type
                  </label>
                  <select
                    value={selectedType}
                    onChange={(e) => handleFilterChange('type', e.target.value)}
                    className="input w-full"
                  >
                    <option value="">All Types</option>
                    {documentTypes.map((type) => (
                      <option key={type.id} value={type.id}>
                        {type.name}
                      </option>
                    ))}
                  </select>
                </div>
                
                {/* Status Filter */}
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">
                    Status
                  </label>
                  <select
                    value={selectedStatus}
                    onChange={(e) => handleFilterChange('status', e.target.value)}
                    className="input w-full"
                  >
                    <option value="">All Statuses</option>
                    {Object.entries(statusConfig).map(([key, config]) => (
                      <option key={key} value={key}>
                        {config.label}
                      </option>
                    ))}
                  </select>
                </div>
                
                {/* Clear Filters */}
                <div className="flex items-end">
                  {hasActiveFilters && (
                    <button
                      onClick={clearFilters}
                      className="btn-ghost inline-flex items-center text-gray-600"
                    >
                      <XMarkIcon className="h-5 w-5 mr-1" />
                      Clear Filters
                    </button>
                  )}
                </div>
              </div>
            </div>
          )}
        </div>
      </div>

      {/* Documents Table */}
      <div className="card overflow-hidden">
        <div className="overflow-x-auto">
          <table className="table">
            <thead>
              <tr>
                <th>Reference</th>
                <th>Type</th>
                <th>Entity</th>
                <th>Status</th>
                <th>Next Event</th>
                <th>Days Until</th>
                <th className="text-right">Actions</th>
              </tr>
            </thead>
            <tbody>
              {loading ? (
                <tr>
                  <td colSpan={7} className="text-center py-12">
                    <ArrowPathIcon className="h-8 w-8 animate-spin text-gray-400 mx-auto" />
                    <p className="mt-2 text-sm text-gray-500">Loading documents...</p>
                  </td>
                </tr>
              ) : documents.length === 0 ? (
                <tr>
                  <td colSpan={7} className="text-center py-12">
                    <DocumentTextIcon className="h-12 w-12 text-gray-300 mx-auto" />
                    <p className="mt-2 text-sm text-gray-500">No documents found</p>
                    {canCreate && (
                      <Link
                        to="/documents/new"
                        className="mt-4 inline-flex items-center text-sm text-primary-600 hover:text-primary-700"
                      >
                        <PlusIcon className="h-4 w-4 mr-1" />
                        Add your first document
                      </Link>
                    )}
                  </td>
                </tr>
              ) : (
                documents.map((doc) => {
                  const nextEvent = doc.date_events
                    ?.filter((e) => e.days_until !== undefined)
                    .sort((a, b) => (a.days_until || 0) - (b.days_until || 0))[0];
                  
                  const status = statusConfig[doc.status as keyof typeof statusConfig] || statusConfig.active;
                  
                  return (
                    <tr key={doc.id}>
                      <td>
                        <Link
                          to={`/documents/${doc.id}`}
                          className="font-medium text-primary-600 hover:text-primary-700"
                        >
                          {doc.reference_number}
                        </Link>
                      </td>
                      <td>
                        <span className="inline-flex items-center px-2 py-1 rounded-md bg-gray-100 text-xs font-medium text-gray-700">
                          {doc.document_type?.code}
                        </span>
                      </td>
                      <td className="font-medium">{doc.entity_name}</td>
                      <td>
                        <span className={status.class}>{status.label}</span>
                      </td>
                      <td>
                        {nextEvent ? (
                          <div>
                            <p className="text-sm font-medium">{nextEvent.label}</p>
                            <p className="text-xs text-gray-500">
                              {format(new Date(nextEvent.event_date), 'MMM d, yyyy')}
                            </p>
                          </div>
                        ) : (
                          <span className="text-gray-400">—</span>
                        )}
                      </td>
                      <td>
                        {nextEvent?.days_until !== undefined ? (
                          <span className={`font-semibold ${
                            nextEvent.days_until <= 0 ? 'text-red-600' :
                            nextEvent.days_until <= 7 ? 'text-red-500' :
                            nextEvent.days_until <= 30 ? 'text-amber-500' :
                            nextEvent.days_until <= 60 ? 'text-yellow-500' :
                            'text-green-600'
                          }`}>
                            {nextEvent.days_until <= 0
                              ? `${Math.abs(nextEvent.days_until)} days ago`
                              : `${nextEvent.days_until} days`}
                          </span>
                        ) : (
                          <span className="text-gray-400">—</span>
                        )}
                      </td>
                      <td className="text-right">
                        <div className="flex justify-end gap-2">
                          <Link
                            to={`/documents/${doc.id}`}
                            className="p-1 text-gray-400 hover:text-gray-600"
                            title="View"
                          >
                            <EyeIcon className="h-5 w-5" />
                          </Link>
                          {canEdit && (
                            <Link
                              to={`/documents/${doc.id}/edit`}
                              className="p-1 text-gray-400 hover:text-gray-600"
                              title="Edit"
                            >
                              <PencilSquareIcon className="h-5 w-5" />
                            </Link>
                          )}
                        </div>
                      </td>
                    </tr>
                  );
                })
              )}
            </tbody>
          </table>
        </div>
        
        {/* Pagination */}
        {pagination && pagination.pages > 1 && (
          <div className="flex items-center justify-between border-t border-gray-200 bg-white px-4 py-3 sm:px-6">
            <div className="flex flex-1 justify-between sm:hidden">
              <button
                onClick={() => goToPage(pagination.page - 1)}
                disabled={pagination.page <= 1}
                className="btn-secondary"
              >
                Previous
              </button>
              <button
                onClick={() => goToPage(pagination.page + 1)}
                disabled={pagination.page >= pagination.pages}
                className="btn-secondary"
              >
                Next
              </button>
            </div>
            <div className="hidden sm:flex sm:flex-1 sm:items-center sm:justify-between">
              <div>
                <p className="text-sm text-gray-700">
                  Showing <span className="font-medium">{(pagination.page - 1) * pagination.per_page + 1}</span> to{' '}
                  <span className="font-medium">
                    {Math.min(pagination.page * pagination.per_page, pagination.total)}
                  </span>{' '}
                  of <span className="font-medium">{pagination.total}</span> results
                </p>
              </div>
              <div>
                <nav className="isolate inline-flex -space-x-px rounded-md shadow-sm">
                  <button
                    onClick={() => goToPage(pagination.page - 1)}
                    disabled={pagination.page <= 1}
                    className="relative inline-flex items-center rounded-l-md px-2 py-2 text-gray-400 ring-1 ring-inset ring-gray-300 hover:bg-gray-50 disabled:opacity-50 disabled:cursor-not-allowed"
                  >
                    <ChevronLeftIcon className="h-5 w-5" />
                  </button>
                  {Array.from({ length: Math.min(5, pagination.pages) }, (_, i) => {
                    let pageNum;
                    if (pagination.pages <= 5) {
                      pageNum = i + 1;
                    } else if (pagination.page <= 3) {
                      pageNum = i + 1;
                    } else if (pagination.page >= pagination.pages - 2) {
                      pageNum = pagination.pages - 4 + i;
                    } else {
                      pageNum = pagination.page - 2 + i;
                    }
                    return (
                      <button
                        key={pageNum}
                        onClick={() => goToPage(pageNum)}
                        className={`relative inline-flex items-center px-4 py-2 text-sm font-semibold ${
                          pageNum === pagination.page
                            ? 'z-10 bg-primary-600 text-white focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-primary-600'
                            : 'text-gray-900 ring-1 ring-inset ring-gray-300 hover:bg-gray-50'
                        }`}
                      >
                        {pageNum}
                      </button>
                    );
                  })}
                  <button
                    onClick={() => goToPage(pagination.page + 1)}
                    disabled={pagination.page >= pagination.pages}
                    className="relative inline-flex items-center rounded-r-md px-2 py-2 text-gray-400 ring-1 ring-inset ring-gray-300 hover:bg-gray-50 disabled:opacity-50 disabled:cursor-not-allowed"
                  >
                    <ChevronRightIcon className="h-5 w-5" />
                  </button>
                </nav>
              </div>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
