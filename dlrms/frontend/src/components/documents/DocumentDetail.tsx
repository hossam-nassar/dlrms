// Document Detail Component
import { useEffect, useState } from 'react';
import { useParams, Link, useNavigate } from 'react-router-dom';
import {
  ArrowLeftIcon,
  PencilSquareIcon,
  ArrowPathIcon,
  TrashIcon,
  DocumentDuplicateIcon,
  PaperClipIcon,
  ClockIcon,
  CalendarIcon,
  UserIcon,
  BuildingOfficeIcon,
  CheckCircleIcon,
  ExclamationTriangleIcon,
  XCircleIcon,
  ArrowUpTrayIcon,
} from '@heroicons/react/24/outline';
import { useAuthStore } from '@/stores/authStore';
import { documentsApi, attachmentsApi, auditApi } from '@/services/api';
import { Document, Attachment, AuditLog, DateEvent } from '@/types';
import toast from 'react-hot-toast';
import { format, formatDistanceToNow } from 'date-fns';

const statusConfig = {
  active: { label: 'Active', labelAr: 'نشط', class: 'badge-active', icon: CheckCircleIcon },
  upcoming: { label: 'Upcoming', labelAr: 'قادم', class: 'badge-upcoming', icon: ClockIcon },
  warning: { label: 'Warning', labelAr: 'تحذير', class: 'badge-warning', icon: ExclamationTriangleIcon },
  critical: { label: 'Critical', labelAr: 'حرج', class: 'badge-critical', icon: ExclamationTriangleIcon },
  expired: { label: 'Expired', labelAr: 'منتهي', class: 'badge-expired', icon: XCircleIcon },
};

export default function DocumentDetail() {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();
  const { hasPermission } = useAuthStore();
  
  const [document, setDocument] = useState<Document | null>(null);
  const [attachments, setAttachments] = useState<Attachment[]>([]);
  const [history, setHistory] = useState<AuditLog[]>([]);
  const [loading, setLoading] = useState(true);
  const [activeTab, setActiveTab] = useState<'details' | 'events' | 'attachments' | 'history'>('details');
  const [uploading, setUploading] = useState(false);
  const [showRenewModal, setShowRenewModal] = useState(false);
  const [showDeleteModal, setShowDeleteModal] = useState(false);
  const [renewing, setRenewing] = useState(false);
  const [deleting, setDeleting] = useState(false);

  const canEdit = hasPermission('documents:update');
  const canDelete = hasPermission('documents:delete');
  const canRenew = hasPermission('documents:renew');

  useEffect(() => {
    if (id) {
      fetchDocument();
    }
  }, [id]);

  const fetchDocument = async () => {
    if (!id) return;
    
    setLoading(true);
    try {
      const [docData, attachData, historyData] = await Promise.all([
        documentsApi.getById(parseInt(id)),
        attachmentsApi.getByDocument(parseInt(id)),
        auditApi.getEntityHistory('document', parseInt(id)),
      ]);
      
      setDocument(docData);
      setAttachments(attachData);
      setHistory(historyData);
    } catch (error) {
      console.error('Failed to fetch document:', error);
      toast.error('Failed to load document');
      navigate('/documents');
    } finally {
      setLoading(false);
    }
  };

  const handleFileUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const files = e.target.files;
    if (!files || !id) return;

    setUploading(true);
    try {
      for (const file of Array.from(files)) {
        await attachmentsApi.upload(parseInt(id), file);
      }
      toast.success('Files uploaded successfully');
      const attachData = await attachmentsApi.getByDocument(parseInt(id));
      setAttachments(attachData);
    } catch (error) {
      console.error('Upload failed:', error);
      toast.error('Failed to upload files');
    } finally {
      setUploading(false);
    }
  };

  const handleDeleteAttachment = async (attachmentId: number) => {
    if (!id) return;
    
    try {
      await attachmentsApi.delete(attachmentId);
      toast.success('Attachment deleted');
      setAttachments(attachments.filter((a) => a.id !== attachmentId));
    } catch {
      toast.error('Failed to delete attachment');
    }
  };

  const handleRenew = async () => {
    if (!id) return;
    
    setRenewing(true);
    try {
      const renewed = await documentsApi.renew(parseInt(id));
      toast.success('Document renewed successfully');
      setShowRenewModal(false);
      // Navigate to edit the renewed document
      navigate(`/documents/${renewed.id}/edit`);
    } catch (error) {
      console.error('Renew failed:', error);
      toast.error('Failed to renew document');
    } finally {
      setRenewing(false);
    }
  };

  const handleDelete = async () => {
    if (!id) return;
    
    setDeleting(true);
    try {
      await documentsApi.delete(parseInt(id));
      toast.success('Document deleted');
      navigate('/documents');
    } catch {
      toast.error('Failed to delete document');
    } finally {
      setDeleting(false);
    }
  };

  const formatFileSize = (bytes: number) => {
    if (bytes < 1024) return `${bytes} B`;
    if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
    return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center min-h-96">
        <ArrowPathIcon className="h-8 w-8 animate-spin text-gray-400" />
      </div>
    );
  }

  if (!document) {
    return (
      <div className="text-center py-12">
        <p className="text-gray-500">Document not found</p>
        <Link to="/documents" className="text-primary-600 hover:text-primary-700 mt-2 inline-block">
          Back to Documents
        </Link>
      </div>
    );
  }

  const status = statusConfig[document.status as keyof typeof statusConfig] || statusConfig.active;
  const StatusIcon = status.icon;

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div className="flex items-center gap-4">
          <Link
            to="/documents"
            className="p-2 text-gray-400 hover:text-gray-600 hover:bg-gray-100 rounded-lg"
          >
            <ArrowLeftIcon className="h-5 w-5" />
          </Link>
          <div>
            <div className="flex items-center gap-3">
              <h1 className="text-2xl font-bold text-gray-900">{document.reference_number}</h1>
              <span className={status.class}>
                <StatusIcon className="h-4 w-4 mr-1 inline" />
                {status.label}
              </span>
            </div>
            <p className="mt-1 text-sm text-gray-500">
              {document.document_type?.name} • Version {document.version}
            </p>
          </div>
        </div>
        
        <div className="flex gap-3">
          {canRenew && (
            <button
              onClick={() => setShowRenewModal(true)}
              className="btn-secondary inline-flex items-center"
            >
              <DocumentDuplicateIcon className="h-5 w-5 mr-2" />
              Renew
            </button>
          )}
          {canEdit && (
            <Link
              to={`/documents/${document.id}/edit`}
              className="btn-secondary inline-flex items-center"
            >
              <PencilSquareIcon className="h-5 w-5 mr-2" />
              Edit
            </Link>
          )}
          {canDelete && (
            <button
              onClick={() => setShowDeleteModal(true)}
              className="btn-danger inline-flex items-center"
            >
              <TrashIcon className="h-5 w-5 mr-2" />
              Delete
            </button>
          )}
        </div>
      </div>

      {/* Tabs */}
      <div className="border-b border-gray-200">
        <nav className="-mb-px flex gap-6">
          {['details', 'events', 'attachments', 'history'].map((tab) => (
            <button
              key={tab}
              onClick={() => setActiveTab(tab as typeof activeTab)}
              className={`py-4 px-1 border-b-2 font-medium text-sm capitalize ${
                activeTab === tab
                  ? 'border-primary-600 text-primary-600'
                  : 'border-transparent text-gray-500 hover:text-gray-700 hover:border-gray-300'
              }`}
            >
              {tab}
              {tab === 'attachments' && attachments.length > 0 && (
                <span className="ml-2 bg-gray-100 text-gray-600 py-0.5 px-2 rounded-full text-xs">
                  {attachments.length}
                </span>
              )}
            </button>
          ))}
        </nav>
      </div>

      {/* Tab Content */}
      {activeTab === 'details' && (
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          {/* Main Info */}
          <div className="lg:col-span-2 space-y-6">
            {/* Basic Details */}
            <div className="card">
              <div className="card-header">
                <h3 className="text-lg font-semibold">Document Information</h3>
              </div>
              <div className="card-body">
                <dl className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                  <div>
                    <dt className="text-sm font-medium text-gray-500">Reference Number</dt>
                    <dd className="mt-1 text-sm text-gray-900">{document.reference_number}</dd>
                  </div>
                  <div>
                    <dt className="text-sm font-medium text-gray-500">Document Type</dt>
                    <dd className="mt-1 text-sm text-gray-900">
                      <span className="inline-flex items-center px-2 py-1 rounded-md bg-gray-100 text-xs font-medium text-gray-700">
                        {document.document_type?.code}
                      </span>
                      <span className="ml-2">{document.document_type?.name}</span>
                    </dd>
                  </div>
                  <div>
                    <dt className="text-sm font-medium text-gray-500 flex items-center">
                      <BuildingOfficeIcon className="h-4 w-4 mr-1" />
                      Entity Name
                    </dt>
                    <dd className="mt-1 text-sm text-gray-900">{document.entity_name}</dd>
                  </div>
                  <div>
                    <dt className="text-sm font-medium text-gray-500 flex items-center">
                      <UserIcon className="h-4 w-4 mr-1" />
                      Owner
                    </dt>
                    <dd className="mt-1 text-sm text-gray-900">{document.owner?.full_name || 'Unassigned'}</dd>
                  </div>
                </dl>
              </div>
            </div>

            {/* Custom Fields */}
            {document.field_values && document.field_values.length > 0 && (
              <div className="card">
                <div className="card-header">
                  <h3 className="text-lg font-semibold">Custom Fields</h3>
                </div>
                <div className="card-body">
                  <dl className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                    {document.field_values.map((fv) => (
                      <div key={fv.id}>
                        <dt className="text-sm font-medium text-gray-500">
                          {fv.field_definition?.label || 'Field'}
                        </dt>
                        <dd className="mt-1 text-sm text-gray-900">
                          {fv.field_definition?.field_type === 'date' && fv.value_date
                            ? format(new Date(fv.value_date), 'MMM d, yyyy')
                            : fv.field_definition?.field_type === 'number'
                            ? fv.value_number?.toLocaleString()
                            : fv.field_definition?.field_type === 'boolean'
                            ? fv.value_boolean ? 'Yes' : 'No'
                            : fv.value_text || '—'}
                        </dd>
                      </div>
                    ))}
                  </dl>
                </div>
              </div>
            )}

            {/* Notes */}
            {document.notes && (
              <div className="card">
                <div className="card-header">
                  <h3 className="text-lg font-semibold">Notes</h3>
                </div>
                <div className="card-body">
                  <p className="text-sm text-gray-700 whitespace-pre-wrap">{document.notes}</p>
                </div>
              </div>
            )}
          </div>

          {/* Sidebar */}
          <div className="space-y-6">
            {/* Status Card */}
            <div className="card">
              <div className="card-body">
                <div className={`p-4 rounded-lg ${
                  document.status === 'active' ? 'bg-green-50' :
                  document.status === 'upcoming' ? 'bg-blue-50' :
                  document.status === 'warning' ? 'bg-amber-50' :
                  document.status === 'critical' ? 'bg-red-50' :
                  'bg-red-100'
                }`}>
                  <div className="flex items-center">
                    <StatusIcon className={`h-8 w-8 ${
                      document.status === 'active' ? 'text-green-600' :
                      document.status === 'upcoming' ? 'text-blue-600' :
                      document.status === 'warning' ? 'text-amber-600' :
                      'text-red-600'
                    }`} />
                    <div className="ml-3">
                      <p className="text-sm font-medium text-gray-900">{status.label}</p>
                      <p className="text-xs text-gray-500">{status.labelAr}</p>
                    </div>
                  </div>
                </div>
              </div>
            </div>

            {/* Quick Info */}
            <div className="card">
              <div className="card-header">
                <h3 className="text-sm font-semibold text-gray-500 uppercase tracking-wide">Timeline</h3>
              </div>
              <div className="card-body space-y-4">
                <div className="flex items-center text-sm">
                  <CalendarIcon className="h-5 w-5 text-gray-400 mr-3" />
                  <div>
                    <p className="font-medium">Created</p>
                    <p className="text-gray-500">
                      {format(new Date(document.created_at), 'MMM d, yyyy')}
                    </p>
                  </div>
                </div>
                <div className="flex items-center text-sm">
                  <ClockIcon className="h-5 w-5 text-gray-400 mr-3" />
                  <div>
                    <p className="font-medium">Last Updated</p>
                    <p className="text-gray-500">
                      {formatDistanceToNow(new Date(document.updated_at), { addSuffix: true })}
                    </p>
                  </div>
                </div>
              </div>
            </div>

            {/* Version History Link */}
            {document.parent_document_id && (
              <div className="card">
                <div className="card-body">
                  <Link
                    to={`/documents/${document.parent_document_id}`}
                    className="text-sm text-primary-600 hover:text-primary-700 flex items-center"
                  >
                    <ArrowLeftIcon className="h-4 w-4 mr-2" />
                    View Previous Version
                  </Link>
                </div>
              </div>
            )}
          </div>
        </div>
      )}

      {activeTab === 'events' && (
        <div className="card">
          <div className="card-header">
            <h3 className="text-lg font-semibold">Date Events</h3>
          </div>
          <div className="card-body">
            {document.date_events && document.date_events.length > 0 ? (
              <div className="space-y-4">
                {document.date_events
                  .sort((a, b) => new Date(a.event_date).getTime() - new Date(b.event_date).getTime())
                  .map((event: DateEvent) => {
                    const isPast = event.days_until !== undefined && event.days_until < 0;
                    const isClose = event.days_until !== undefined && event.days_until >= 0 && event.days_until <= 30;
                    
                    return (
                      <div
                        key={event.id}
                        className={`p-4 rounded-lg border-l-4 ${
                          isPast
                            ? 'bg-red-50 border-red-500'
                            : isClose
                            ? 'bg-amber-50 border-amber-500'
                            : 'bg-gray-50 border-gray-300'
                        }`}
                      >
                        <div className="flex justify-between items-start">
                          <div>
                            <p className="font-medium text-gray-900">{event.label}</p>
                            <p className="text-sm text-gray-500 mt-1">
                              {format(new Date(event.event_date), 'EEEE, MMMM d, yyyy')}
                            </p>
                          </div>
                          <div className="text-right">
                            <p className={`text-lg font-bold ${
                              isPast ? 'text-red-600' :
                              isClose ? 'text-amber-600' :
                              'text-gray-900'
                            }`}>
                              {event.days_until !== undefined && (
                                event.days_until < 0
                                  ? `${Math.abs(event.days_until)} days ago`
                                  : event.days_until === 0
                                  ? 'Today'
                                  : `${event.days_until} days`
                              )}
                            </p>
                            {event.notify_before_days && event.notify_before_days.length > 0 && (
                              <p className="text-xs text-gray-500 mt-1">
                                Notifications: {event.notify_before_days.join(', ')} days before
                              </p>
                            )}
                          </div>
                        </div>
                      </div>
                    );
                  })}
              </div>
            ) : (
              <p className="text-gray-500 text-center py-8">No date events configured</p>
            )}
          </div>
        </div>
      )}

      {activeTab === 'attachments' && (
        <div className="card">
          <div className="card-header flex justify-between items-center">
            <h3 className="text-lg font-semibold">Attachments</h3>
            {canEdit && (
              <label className="btn-secondary inline-flex items-center cursor-pointer">
                <ArrowUpTrayIcon className="h-5 w-5 mr-2" />
                {uploading ? 'Uploading...' : 'Upload'}
                <input
                  type="file"
                  multiple
                  onChange={handleFileUpload}
                  className="hidden"
                  disabled={uploading}
                />
              </label>
            )}
          </div>
          <div className="card-body">
            {attachments.length > 0 ? (
              <ul className="divide-y divide-gray-200">
                {attachments.map((attachment) => (
                  <li key={attachment.id} className="py-4 flex items-center justify-between">
                    <div className="flex items-center min-w-0">
                      <PaperClipIcon className="h-5 w-5 text-gray-400 flex-shrink-0" />
                      <div className="ml-3 min-w-0">
                        <p className="text-sm font-medium text-gray-900 truncate">
                          {attachment.original_filename}
                        </p>
                        <p className="text-xs text-gray-500">
                          {formatFileSize(attachment.file_size)} • {attachment.mime_type}
                        </p>
                      </div>
                    </div>
                    <div className="flex items-center gap-2">
                      <a
                        href={`/api/attachments/${attachment.id}/download`}
                        className="text-primary-600 hover:text-primary-700 text-sm"
                      >
                        Download
                      </a>
                      {canEdit && (
                        <button
                          onClick={() => handleDeleteAttachment(attachment.id)}
                          className="text-red-600 hover:text-red-700 text-sm"
                        >
                          Delete
                        </button>
                      )}
                    </div>
                  </li>
                ))}
              </ul>
            ) : (
              <div className="text-center py-8">
                <PaperClipIcon className="h-12 w-12 text-gray-300 mx-auto" />
                <p className="mt-2 text-sm text-gray-500">No attachments</p>
              </div>
            )}
          </div>
        </div>
      )}

      {activeTab === 'history' && (
        <div className="card">
          <div className="card-header">
            <h3 className="text-lg font-semibold">Activity History</h3>
          </div>
          <div className="card-body">
            {history.length > 0 ? (
              <div className="flow-root">
                <ul className="-mb-8">
                  {history.map((log, idx) => (
                    <li key={log.id}>
                      <div className="relative pb-8">
                        {idx !== history.length - 1 && (
                          <span
                            className="absolute left-4 top-4 -ml-px h-full w-0.5 bg-gray-200"
                            aria-hidden="true"
                          />
                        )}
                        <div className="relative flex space-x-3">
                          <div>
                            <span className={`h-8 w-8 rounded-full flex items-center justify-center ring-8 ring-white ${
                              log.action === 'create' ? 'bg-green-500' :
                              log.action === 'update' ? 'bg-blue-500' :
                              log.action === 'delete' ? 'bg-red-500' :
                              'bg-gray-500'
                            }`}>
                              {log.action === 'create' && <CheckCircleIcon className="h-5 w-5 text-white" />}
                              {log.action === 'update' && <PencilSquareIcon className="h-5 w-5 text-white" />}
                              {log.action === 'delete' && <TrashIcon className="h-5 w-5 text-white" />}
                              {!['create', 'update', 'delete'].includes(log.action) && (
                                <ClockIcon className="h-5 w-5 text-white" />
                              )}
                            </span>
                          </div>
                          <div className="flex min-w-0 flex-1 justify-between space-x-4 pt-1.5">
                            <div>
                              <p className="text-sm text-gray-500">
                                <span className="font-medium text-gray-900 capitalize">{log.action}</span>
                                {' by '}
                                <span className="font-medium text-gray-900">{log.user?.full_name || 'System'}</span>
                              </p>
                              {log.changes && Object.keys(log.changes).length > 0 && (
                                <div className="mt-2 text-xs text-gray-500">
                                  {Object.entries(log.changes).slice(0, 3).map(([key, value]) => (
                                    <p key={key}>
                                      <span className="font-medium">{key}:</span> {String(value)}
                                    </p>
                                  ))}
                                  {Object.keys(log.changes).length > 3 && (
                                    <p className="text-gray-400">
                                      +{Object.keys(log.changes).length - 3} more changes
                                    </p>
                                  )}
                                </div>
                              )}
                            </div>
                            <div className="whitespace-nowrap text-right text-sm text-gray-500">
                              <time dateTime={log.created_at}>
                                {formatDistanceToNow(new Date(log.created_at), { addSuffix: true })}
                              </time>
                            </div>
                          </div>
                        </div>
                      </div>
                    </li>
                  ))}
                </ul>
              </div>
            ) : (
              <p className="text-gray-500 text-center py-8">No activity recorded</p>
            )}
          </div>
        </div>
      )}

      {/* Renew Modal */}
      {showRenewModal && (
        <div className="fixed inset-0 bg-gray-500 bg-opacity-75 flex items-center justify-center z-50">
          <div className="bg-white rounded-lg shadow-xl max-w-md w-full mx-4 p-6">
            <h3 className="text-lg font-semibold text-gray-900">Renew Document</h3>
            <p className="mt-2 text-sm text-gray-500">
              This will create a new version of the document with incremented version number.
              The current document will be marked as archived.
            </p>
            <div className="mt-6 flex justify-end gap-3">
              <button
                onClick={() => setShowRenewModal(false)}
                className="btn-secondary"
                disabled={renewing}
              >
                Cancel
              </button>
              <button
                onClick={handleRenew}
                className="btn-primary"
                disabled={renewing}
              >
                {renewing ? 'Renewing...' : 'Confirm Renewal'}
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Delete Modal */}
      {showDeleteModal && (
        <div className="fixed inset-0 bg-gray-500 bg-opacity-75 flex items-center justify-center z-50">
          <div className="bg-white rounded-lg shadow-xl max-w-md w-full mx-4 p-6">
            <h3 className="text-lg font-semibold text-gray-900">Delete Document</h3>
            <p className="mt-2 text-sm text-gray-500">
              Are you sure you want to delete this document? This action cannot be undone.
              All attachments and history will also be deleted.
            </p>
            <div className="mt-6 flex justify-end gap-3">
              <button
                onClick={() => setShowDeleteModal(false)}
                className="btn-secondary"
                disabled={deleting}
              >
                Cancel
              </button>
              <button
                onClick={handleDelete}
                className="btn-danger"
                disabled={deleting}
              >
                {deleting ? 'Deleting...' : 'Delete Document'}
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
