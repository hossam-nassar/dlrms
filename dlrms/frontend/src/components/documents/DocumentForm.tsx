// Document Form Component
import { useEffect, useState } from 'react';
import { useParams, useNavigate, Link } from 'react-router-dom';
import { useForm, useFieldArray, Controller } from 'react-hook-form';
import {
  ArrowLeftIcon,
  PlusIcon,
  TrashIcon,
  ArrowPathIcon,
  CalendarIcon,
} from '@heroicons/react/24/outline';
import { documentsApi, documentTypesApi, usersApi } from '@/services/api';
import { DocumentType, User, Document, FieldDefinition } from '@/types';
import toast from 'react-hot-toast';
import { format } from 'date-fns';

interface DateEventInput {
  label: string;
  label_ar?: string;
  event_date: string;
  notify_before_days: number[];
  priority: number;
}

interface FieldValueInput {
  field_definition_id: number;
  value_text?: string;
  value_number?: number;
  value_date?: string;
  value_boolean?: boolean;
}

interface DocumentFormData {
  document_type_id: number;
  reference_number: string;
  entity_name: string;
  entity_name_ar?: string;
  owner_id?: number;
  notes?: string;
  field_values: FieldValueInput[];
  date_events: DateEventInput[];
}

export default function DocumentForm() {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();
  const isEdit = Boolean(id);
  
  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [documentTypes, setDocumentTypes] = useState<DocumentType[]>([]);
  const [users, setUsers] = useState<User[]>([]);
  const [selectedType, setSelectedType] = useState<DocumentType | null>(null);
  const [existingDocument, setExistingDocument] = useState<Document | null>(null);

  const {
    register,
    control,
    handleSubmit,
    watch,
    setValue,
    reset,
    formState: { errors },
  } = useForm<DocumentFormData>({
    defaultValues: {
      field_values: [],
      date_events: [],
    },
  });

  const { fields: dateEventFields, append: appendDateEvent, remove: removeDateEvent } = useFieldArray({
    control,
    name: 'date_events',
  });

  const watchedTypeId = watch('document_type_id');

  useEffect(() => {
    fetchInitialData();
  }, []);

  useEffect(() => {
    if (watchedTypeId && documentTypes.length > 0) {
      const type = documentTypes.find((t) => t.id === Number(watchedTypeId));
      setSelectedType(type || null);
      
      // If creating new document and type selected, initialize field values and date events
      if (!isEdit && type) {
        initializeFieldsForType(type);
      }
    }
  }, [watchedTypeId, documentTypes, isEdit]);

  const fetchInitialData = async () => {
    setLoading(true);
    try {
      const [typesData, usersResponse] = await Promise.all([
        documentTypesApi.getAll(),
        usersApi.getAll({ is_active: true, page_size: 100 }),
      ]);
      
      setDocumentTypes(typesData);
      setUsers(usersResponse.items);

      if (isEdit && id) {
        const doc = await documentsApi.getById(parseInt(id));
        setExistingDocument(doc);
        
        // Find and set the type
        const type = typesData.find((t: DocumentType) => t.id === doc.document_type_id);
        setSelectedType(type || null);
        
        // Populate form with existing data
        reset({
          document_type_id: doc.document_type_id,
          reference_number: doc.reference_number,
          entity_name: doc.entity_name,
          entity_name_ar: doc.entity_name_ar || '',
          owner_id: doc.owner_id,
          notes: doc.notes || '',
          field_values: doc.field_values?.map((fv) => ({
            field_definition_id: fv.field_definition_id,
            value_text: fv.value_text || '',
            value_number: fv.value_number,
            value_date: fv.value_date ? format(new Date(fv.value_date), 'yyyy-MM-dd') : '',
            value_boolean: fv.value_boolean,
          })) || [],
          date_events: doc.date_events?.map((de) => ({
            label: de.label,
            label_ar: de.label_ar || '',
            event_date: format(new Date(de.event_date), 'yyyy-MM-dd'),
            notify_before_days: de.notify_before_days || [],
            priority: de.priority || 1,
          })) || [],
        });
      }
    } catch (error) {
      console.error('Failed to fetch data:', error);
      toast.error('Failed to load form data');
    } finally {
      setLoading(false);
    }
  };

  const initializeFieldsForType = (type: DocumentType) => {
    // Initialize field values from field definitions
    const fieldValues: FieldValueInput[] = (type.field_definitions || []).map((fd: FieldDefinition) => ({
      field_definition_id: fd.id,
      value_text: fd.default_value || '',
      value_number: undefined,
      value_date: '',
      value_boolean: false,
    }));
    setValue('field_values', fieldValues);

    // Initialize date events from templates
    const dateEvents: DateEventInput[] = (type.date_event_templates || []).map((template) => ({
      label: template.label,
      label_ar: template.label_ar || '',
      event_date: '',
      notify_before_days: template.default_notify_days || [],
      priority: template.priority || 1,
    }));
    setValue('date_events', dateEvents);
  };

  const onSubmit = async (data: DocumentFormData) => {
    setSubmitting(true);
    try {
      // Transform field values to proper format
      const transformedData = {
        ...data,
        document_type_id: Number(data.document_type_id),
        owner_id: data.owner_id ? Number(data.owner_id) : undefined,
        field_values: data.field_values.map((fv, index) => {
          const fieldDef = selectedType?.field_definitions?.[index];
          return {
            field_definition_id: fv.field_definition_id,
            value_text: fieldDef?.field_type === 'text' || fieldDef?.field_type === 'select' ? fv.value_text : undefined,
            value_number: fieldDef?.field_type === 'number' ? Number(fv.value_number) : undefined,
            value_date: fieldDef?.field_type === 'date' && fv.value_date ? fv.value_date : undefined,
            value_boolean: fieldDef?.field_type === 'boolean' ? Boolean(fv.value_boolean) : undefined,
          };
        }),
        date_events: data.date_events.map((de) => ({
          ...de,
          notify_before_days: Array.isArray(de.notify_before_days) 
            ? de.notify_before_days.map(Number)
            : String(de.notify_before_days).split(',').map((n) => parseInt(n.trim())).filter(Boolean),
        })),
      };

      if (isEdit && id) {
        await documentsApi.update(parseInt(id), transformedData);
        toast.success('Document updated successfully');
      } else {
        const created = await documentsApi.create(transformedData);
        toast.success('Document created successfully');
        navigate(`/documents/${created.id}`);
        return;
      }
      
      navigate(`/documents/${id}`);
    } catch (error: unknown) {
      console.error('Submit failed:', error);
      const errorMessage = error instanceof Error ? error.message : 'Failed to save document';
      toast.error(errorMessage);
    } finally {
      setSubmitting(false);
    }
  };

  const renderFieldInput = (fieldDef: FieldDefinition, index: number) => {
    const fieldName = `field_values.${index}` as const;
    
    switch (fieldDef.field_type) {
      case 'text':
        return (
          <input
            type="text"
            {...register(`${fieldName}.value_text`)}
            className="input w-full"
            placeholder={fieldDef.placeholder || ''}
          />
        );
      
      case 'number':
        return (
          <input
            type="number"
            {...register(`${fieldName}.value_number`, { valueAsNumber: true })}
            className="input w-full"
            placeholder={fieldDef.placeholder || ''}
          />
        );
      
      case 'date':
        return (
          <div className="relative">
            <CalendarIcon className="absolute left-3 top-1/2 -translate-y-1/2 h-5 w-5 text-gray-400" />
            <input
              type="date"
              {...register(`${fieldName}.value_date`)}
              className="input w-full pl-10"
            />
          </div>
        );
      
      case 'boolean':
        return (
          <Controller
            name={`${fieldName}.value_boolean`}
            control={control}
            render={({ field }) => (
              <label className="flex items-center">
                <input
                  type="checkbox"
                  checked={field.value || false}
                  onChange={(e) => field.onChange(e.target.checked)}
                  className="h-4 w-4 rounded border-gray-300 text-primary-600 focus:ring-primary-600"
                />
                <span className="ml-2 text-sm text-gray-600">Yes</span>
              </label>
            )}
          />
        );
      
      case 'select':
        return (
          <select {...register(`${fieldName}.value_text`)} className="input w-full">
            <option value="">Select...</option>
            {fieldDef.options?.map((opt) => (
              <option key={opt} value={opt}>
                {opt}
              </option>
            ))}
          </select>
        );
      
      default:
        return (
          <input
            type="text"
            {...register(`${fieldName}.value_text`)}
            className="input w-full"
          />
        );
    }
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center min-h-96">
        <ArrowPathIcon className="h-8 w-8 animate-spin text-gray-400" />
      </div>
    );
  }

  return (
    <div className="max-w-4xl mx-auto">
      {/* Header */}
      <div className="flex items-center gap-4 mb-6">
        <Link
          to={isEdit && id ? `/documents/${id}` : '/documents'}
          className="p-2 text-gray-400 hover:text-gray-600 hover:bg-gray-100 rounded-lg"
        >
          <ArrowLeftIcon className="h-5 w-5" />
        </Link>
        <div>
          <h1 className="text-2xl font-bold text-gray-900">
            {isEdit ? 'Edit Document' : 'New Document'}
          </h1>
          {isEdit && existingDocument && (
            <p className="mt-1 text-sm text-gray-500">
              Editing {existingDocument.reference_number}
            </p>
          )}
        </div>
      </div>

      <form onSubmit={handleSubmit(onSubmit)} className="space-y-6">
        {/* Document Type Selection */}
        <div className="card">
          <div className="card-header">
            <h3 className="text-lg font-semibold">Document Type</h3>
          </div>
          <div className="card-body">
            <select
              {...register('document_type_id', { required: 'Document type is required' })}
              className={`input w-full ${errors.document_type_id ? 'input-error' : ''}`}
              disabled={isEdit}
            >
              <option value="">Select document type...</option>
              {documentTypes.map((type) => (
                <option key={type.id} value={type.id}>
                  [{type.code}] {type.name}
                </option>
              ))}
            </select>
            {errors.document_type_id && (
              <p className="mt-1 text-sm text-red-600">{errors.document_type_id.message}</p>
            )}
            {selectedType && (
              <p className="mt-2 text-sm text-gray-500">{selectedType.description}</p>
            )}
          </div>
        </div>

        {/* Basic Information */}
        <div className="card">
          <div className="card-header">
            <h3 className="text-lg font-semibold">Basic Information</h3>
          </div>
          <div className="card-body">
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">
                  Reference Number <span className="text-red-500">*</span>
                </label>
                <input
                  type="text"
                  {...register('reference_number', { required: 'Reference number is required' })}
                  className={`input w-full ${errors.reference_number ? 'input-error' : ''}`}
                  placeholder="e.g., CR-2024-001"
                />
                {errors.reference_number && (
                  <p className="mt-1 text-sm text-red-600">{errors.reference_number.message}</p>
                )}
              </div>
              
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">
                  Owner
                </label>
                <select {...register('owner_id')} className="input w-full">
                  <option value="">Unassigned</option>
                  {users.map((user) => (
                    <option key={user.id} value={user.id}>
                      {user.full_name}
                    </option>
                  ))}
                </select>
              </div>

              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">
                  Entity Name (English) <span className="text-red-500">*</span>
                </label>
                <input
                  type="text"
                  {...register('entity_name', { required: 'Entity name is required' })}
                  className={`input w-full ${errors.entity_name ? 'input-error' : ''}`}
                  placeholder="Company or entity name"
                />
                {errors.entity_name && (
                  <p className="mt-1 text-sm text-red-600">{errors.entity_name.message}</p>
                )}
              </div>

              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">
                  Entity Name (Arabic)
                </label>
                <input
                  type="text"
                  {...register('entity_name_ar')}
                  className="input w-full"
                  dir="rtl"
                  placeholder="اسم الشركة"
                />
              </div>
            </div>

            <div className="mt-4">
              <label className="block text-sm font-medium text-gray-700 mb-1">
                Notes
              </label>
              <textarea
                {...register('notes')}
                rows={3}
                className="input w-full"
                placeholder="Any additional notes or comments..."
              />
            </div>
          </div>
        </div>

        {/* Custom Fields */}
        {selectedType && selectedType.field_definitions && selectedType.field_definitions.length > 0 && (
          <div className="card">
            <div className="card-header">
              <h3 className="text-lg font-semibold">Document Details</h3>
              <p className="text-sm text-gray-500">Fields specific to {selectedType.name}</p>
            </div>
            <div className="card-body">
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                {selectedType.field_definitions.map((fieldDef, index) => (
                  <div key={fieldDef.id}>
                    <label className="block text-sm font-medium text-gray-700 mb-1">
                      {fieldDef.label}
                      {fieldDef.is_required && <span className="text-red-500"> *</span>}
                    </label>
                    <input
                      type="hidden"
                      {...register(`field_values.${index}.field_definition_id`)}
                      value={fieldDef.id}
                    />
                    {renderFieldInput(fieldDef, index)}
                    {fieldDef.label_ar && (
                      <p className="mt-1 text-xs text-gray-400 text-right" dir="rtl">
                        {fieldDef.label_ar}
                      </p>
                    )}
                  </div>
                ))}
              </div>
            </div>
          </div>
        )}

        {/* Date Events */}
        <div className="card">
          <div className="card-header flex justify-between items-center">
            <div>
              <h3 className="text-lg font-semibold">Date Events</h3>
              <p className="text-sm text-gray-500">Important dates to track and get notified about</p>
            </div>
            <button
              type="button"
              onClick={() => appendDateEvent({
                label: '',
                label_ar: '',
                event_date: '',
                notify_before_days: [7, 30],
                priority: 1,
              })}
              className="btn-secondary inline-flex items-center text-sm"
            >
              <PlusIcon className="h-4 w-4 mr-1" />
              Add Event
            </button>
          </div>
          <div className="card-body">
            {dateEventFields.length > 0 ? (
              <div className="space-y-4">
                {dateEventFields.map((field, index) => (
                  <div
                    key={field.id}
                    className="p-4 border border-gray-200 rounded-lg bg-gray-50"
                  >
                    <div className="flex justify-between items-start mb-4">
                      <span className="text-sm font-medium text-gray-500">Event #{index + 1}</span>
                      <button
                        type="button"
                        onClick={() => removeDateEvent(index)}
                        className="text-red-500 hover:text-red-700"
                      >
                        <TrashIcon className="h-5 w-5" />
                      </button>
                    </div>
                    
                    <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                      <div>
                        <label className="block text-sm font-medium text-gray-700 mb-1">
                          Label (English) <span className="text-red-500">*</span>
                        </label>
                        <input
                          type="text"
                          {...register(`date_events.${index}.label`, { required: true })}
                          className="input w-full"
                          placeholder="e.g., Expiry Date"
                        />
                      </div>
                      
                      <div>
                        <label className="block text-sm font-medium text-gray-700 mb-1">
                          Label (Arabic)
                        </label>
                        <input
                          type="text"
                          {...register(`date_events.${index}.label_ar`)}
                          className="input w-full"
                          dir="rtl"
                          placeholder="تاريخ الانتهاء"
                        />
                      </div>

                      <div>
                        <label className="block text-sm font-medium text-gray-700 mb-1">
                          Event Date <span className="text-red-500">*</span>
                        </label>
                        <div className="relative">
                          <CalendarIcon className="absolute left-3 top-1/2 -translate-y-1/2 h-5 w-5 text-gray-400" />
                          <input
                            type="date"
                            {...register(`date_events.${index}.event_date`, { required: true })}
                            className="input w-full pl-10"
                          />
                        </div>
                      </div>

                      <div>
                        <label className="block text-sm font-medium text-gray-700 mb-1">
                          Priority
                        </label>
                        <select
                          {...register(`date_events.${index}.priority`, { valueAsNumber: true })}
                          className="input w-full"
                        >
                          <option value={1}>Normal</option>
                          <option value={2}>High</option>
                          <option value={3}>Critical</option>
                        </select>
                      </div>

                      <div className="sm:col-span-2">
                        <label className="block text-sm font-medium text-gray-700 mb-1">
                          Notify Before (days)
                        </label>
                        <input
                          type="text"
                          {...register(`date_events.${index}.notify_before_days`)}
                          className="input w-full"
                          placeholder="e.g., 7, 14, 30, 60"
                        />
                        <p className="mt-1 text-xs text-gray-500">
                          Comma-separated list of days before the event to send notifications
                        </p>
                      </div>
                    </div>
                  </div>
                ))}
              </div>
            ) : (
              <div className="text-center py-8 text-gray-500">
                <CalendarIcon className="h-12 w-12 text-gray-300 mx-auto mb-2" />
                <p>No date events configured</p>
                <p className="text-sm">Add events to track important dates</p>
              </div>
            )}
          </div>
        </div>

        {/* Actions */}
        <div className="flex justify-end gap-4">
          <Link
            to={isEdit && id ? `/documents/${id}` : '/documents'}
            className="btn-secondary"
          >
            Cancel
          </Link>
          <button
            type="submit"
            disabled={submitting}
            className="btn-primary inline-flex items-center"
          >
            {submitting && <ArrowPathIcon className="h-5 w-5 mr-2 animate-spin" />}
            {submitting
              ? 'Saving...'
              : isEdit
              ? 'Update Document'
              : 'Create Document'}
          </button>
        </div>
      </form>
    </div>
  );
}
