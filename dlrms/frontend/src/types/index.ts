// DLRMS TypeScript Types

// ===== USER & AUTH =====
export interface User {
  id: number;
  email: string;
  username: string;
  full_name: string;
  full_name_ar?: string;
  phone?: string;
  department?: string;
  department_ar?: string;
  role_id?: number;
  role?: Role;
  is_active: boolean;
  is_superuser: boolean;
  last_login?: string;
  permissions: string[];
  created_at: string;
}

export interface Role {
  id: number;
  name: string;
  name_ar?: string;
  description?: string;
  is_active: boolean;
}

export interface LoginCredentials {
  email: string;
  password: string;
}

export interface AuthTokens {
  access_token: string;
  refresh_token: string;
  token_type: string;
}

// ===== DOCUMENT TYPES =====
export type FieldType = 'text' | 'number' | 'date' | 'boolean' | 'dropdown' | 'multi_select' | 'email' | 'phone' | 'url' | 'textarea';

export interface DropdownOption {
  value: string;
  label_en: string;
  label_ar?: string;
}

export interface FieldDefinition {
  id: number;
  document_type_id?: number;
  field_key: string;
  label_en: string;
  label_ar?: string;
  field_type: FieldType;
  is_required: boolean;
  is_searchable: boolean;
  is_unique: boolean;
  dropdown_options?: DropdownOption[];
  validation_rules?: Record<string, unknown>;
  default_value?: string;
  placeholder?: string;
  placeholder_ar?: string;
  help_text?: string;
  help_text_ar?: string;
  display_order: number;
  display_width?: string;
  is_global: boolean;
}

export interface NotifyRule {
  days_before: number;
  channel: 'in_app' | 'email' | 'both';
}

export interface DateEventTemplate {
  id: number;
  document_type_id: number;
  event_key: string;
  label_en: string;
  label_ar?: string;
  is_required: boolean;
  is_primary_expiry: boolean;
  default_notify_rules?: NotifyRule[];
  display_order: number;
}

export interface DocumentType {
  id: number;
  name_en: string;
  name_ar: string;
  code: string;
  description?: string;
  description_ar?: string;
  icon?: string;
  color?: string;
  is_active: boolean;
  field_definitions: FieldDefinition[];
  date_event_templates: DateEventTemplate[];
  created_at: string;
  updated_at: string;
}

// ===== DOCUMENTS =====
export type DocumentStatus = 'active' | 'upcoming' | 'warning' | 'critical' | 'expired';
export type Confidentiality = 'public' | 'internal' | 'confidential';
export type DocumentSource = 'original' | 'scan' | 'email' | 'portal';

export interface FieldValue {
  id: number;
  document_id: number;
  field_definition_id: number;
  field_key: string;
  value: string | number | boolean | string[] | null;
}

export interface DateEvent {
  id: number;
  document_id: number;
  event_key: string;
  label_en: string;
  label_ar?: string;
  event_date: string;
  is_primary_expiry: boolean;
  notify_rules?: NotifyRule[];
  notifications_enabled: boolean;
  days_until: number;
}

export interface Attachment {
  id: number;
  document_id: number;
  filename: string;
  original_filename: string;
  file_path: string;
  file_type?: string;
  file_size?: number;
  description?: string;
  description_ar?: string;
  is_primary: boolean;
  uploaded_by_id?: number;
  created_at: string;
}

export interface Document {
  id: number;
  document_type_id: number;
  document_type?: DocumentType;
  document_number: string;
  related_entity?: string;
  related_entity_ar?: string;
  issuing_authority?: string;
  issuing_authority_ar?: string;
  owner_id?: number;
  owner?: User;
  tags?: string[];
  confidentiality: Confidentiality;
  source?: DocumentSource;
  qr_value?: string;
  notes?: string;
  notes_ar?: string;
  status: DocumentStatus;
  primary_expiry_date?: string;
  days_until_expiry?: number;
  is_archived: boolean;
  previous_version_id?: number;
  renewal_count: number;
  field_values: FieldValue[];
  date_events: DateEvent[];
  attachments: Attachment[];
  created_at: string;
  updated_at: string;
}

export interface DocumentListItem {
  id: number;
  document_type_id: number;
  document_type_name_en: string;
  document_type_name_ar: string;
  document_type_code: string;
  document_type_color?: string;
  document_number: string;
  related_entity?: string;
  related_entity_ar?: string;
  status: DocumentStatus;
  primary_expiry_date?: string;
  days_until_expiry?: number;
  owner_name?: string;
  is_archived: boolean;
  created_at: string;
}

// ===== SEARCH & FILTERS =====
export interface SearchFilters {
  query?: string;
  document_type_ids?: number[];
  status?: DocumentStatus[];
  owner_ids?: number[];
  tags?: string[];
  expiry_from?: string;
  expiry_to?: string;
  expiring_in_days?: number;
  confidentiality?: Confidentiality[];
  issuing_authority?: string;
  is_archived?: boolean;
}

export interface SavedView {
  id: number;
  user_id: number;
  name: string;
  name_ar?: string;
  description?: string;
  filters: SearchFilters;
  columns?: string[];
  sort_by?: string;
  sort_order?: 'asc' | 'desc';
  is_default: boolean;
  is_shared: boolean;
}

// ===== NOTIFICATIONS =====
export type NotificationType = 'expiry_reminder' | 'critical_alert' | 'expired' | 'date_event' | 'assignment' | 'status_change' | 'system';

export interface Notification {
  id: number;
  user_id: number;
  document_id?: number;
  notification_type: NotificationType;
  title: string;
  title_ar?: string;
  message: string;
  message_ar?: string;
  metadata?: Record<string, unknown>;
  channel: 'in_app' | 'email' | 'both';
  is_read: boolean;
  read_at?: string;
  priority: number;
  created_at: string;
}

// ===== AUDIT =====
export type AuditAction = 'create' | 'update' | 'delete' | 'view' | 'export' | 'login' | 'logout' | 'renew' | 'archive' | 'upload' | 'download';

export interface AuditLog {
  id: number;
  user_id?: number;
  user_name?: string;
  action: AuditAction;
  entity_type: string;
  entity_id?: number;
  entity_name?: string;
  old_values?: Record<string, unknown>;
  new_values?: Record<string, unknown>;
  diff?: Record<string, unknown>;
  ip_address?: string;
  created_at: string;
}

// ===== DASHBOARD =====
export interface DashboardStats {
  total_documents: number;
  active_count: number;
  upcoming_count: number;
  warning_count: number;
  critical_count: number;
  expired_count: number;
  expiring_in_7_days: number;
  expiring_in_30_days: number;
  expiring_in_60_days: number;
}

export interface DocumentTypeStats {
  document_type_id: number;
  document_type_name_en: string;
  document_type_name_ar: string;
  document_type_code: string;
  document_type_color?: string;
  total: number;
  active: number;
  upcoming: number;
  warning: number;
  critical: number;
  expired: number;
}

export interface OwnerStats {
  owner_id: number;
  owner_name: string;
  total: number;
  active: number;
  upcoming: number;
  warning: number;
  critical: number;
  expired: number;
}

export interface UpcomingEvent {
  document_id: number;
  document_number: string;
  document_type_name_en: string;
  document_type_name_ar: string;
  event_key: string;
  event_label_en: string;
  event_label_ar?: string;
  event_date: string;
  days_until: number;
  is_primary_expiry: boolean;
}

export interface DashboardResponse {
  stats: DashboardStats;
  by_type: DocumentTypeStats[];
  by_owner: OwnerStats[];
  upcoming_events: UpcomingEvent[];
  recent_expired: DocumentListItem[];
}

// ===== API RESPONSES =====
export interface PaginatedResponse<T> {
  items: T[];
  total: number;
  page: number;
  page_size: number;
  total_pages: number;
}

export interface ApiError {
  detail: string;
}
