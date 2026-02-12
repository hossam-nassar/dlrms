// DLRMS API Service
import axios, { AxiosError, AxiosInstance, InternalAxiosRequestConfig } from 'axios';
import type {
  AuthTokens,
  LoginCredentials,
  User,
  Role,
  DocumentType,
  Document,
  DocumentListItem,
  SearchFilters,
  Notification,
  AuditLog,
  SavedView,
  DashboardResponse,
  PaginatedResponse,
  Attachment,
} from '@/types';

const API_BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000';

// Create axios instance
const api: AxiosInstance = axios.create({
  baseURL: `${API_BASE_URL}/api`,
  headers: {
    'Content-Type': 'application/json',
  },
});

// Request interceptor to add auth token
api.interceptors.request.use(
  (config: InternalAxiosRequestConfig) => {
    const token = localStorage.getItem('access_token');
    if (token && config.headers) {
      config.headers.Authorization = `Bearer ${token}`;
    }
    return config;
  },
  (error) => Promise.reject(error)
);

// Response interceptor for token refresh
api.interceptors.response.use(
  (response) => response,
  async (error: AxiosError) => {
    const originalRequest = error.config as InternalAxiosRequestConfig & { _retry?: boolean };
    
    if (error.response?.status === 401 && !originalRequest._retry) {
      originalRequest._retry = true;
      
      try {
        const refreshToken = localStorage.getItem('refresh_token');
        if (refreshToken) {
          const response = await axios.post(`${API_BASE_URL}/api/auth/refresh`, {
            refresh_token: refreshToken,
          });
          
          const { access_token, refresh_token } = response.data;
          localStorage.setItem('access_token', access_token);
          localStorage.setItem('refresh_token', refresh_token);
          
          if (originalRequest.headers) {
            originalRequest.headers.Authorization = `Bearer ${access_token}`;
          }
          return api(originalRequest);
        }
      } catch {
        localStorage.removeItem('access_token');
        localStorage.removeItem('refresh_token');
        window.location.href = '/login';
      }
    }
    
    return Promise.reject(error);
  }
);

// ===== AUTH =====
export const authApi = {
  login: async (credentials: LoginCredentials): Promise<AuthTokens> => {
    const { data } = await api.post('/auth/login', credentials);
    return data;
  },
  
  logout: async (): Promise<void> => {
    await api.post('/auth/logout');
  },
  
  getCurrentUser: async (): Promise<User> => {
    const { data } = await api.get('/auth/me');
    return data;
  },
  
  refreshToken: async (refreshToken: string): Promise<AuthTokens> => {
    const { data } = await api.post('/auth/refresh', { refresh_token: refreshToken });
    return data;
  },
};

// ===== USERS =====
export const usersApi = {
  getAll: async (params?: { search?: string; role_id?: number; is_active?: boolean; page?: number; page_size?: number }): Promise<PaginatedResponse<User>> => {
    const { data } = await api.get('/users', { params });
    return data;
  },
  
  getById: async (id: number): Promise<User> => {
    const { data } = await api.get(`/users/${id}`);
    return data;
  },
  
  create: async (userData: Partial<User> & { password: string }): Promise<User> => {
    const { data } = await api.post('/users', userData);
    return data;
  },
  
  update: async (id: number, userData: Partial<User>): Promise<User> => {
    const { data } = await api.put(`/users/${id}`, userData);
    return data;
  },
  
  delete: async (id: number): Promise<void> => {
    await api.delete(`/users/${id}`);
  },
  
  getRoles: async (): Promise<Role[]> => {
    const { data } = await api.get('/users/roles');
    return data;
  },
};

// ===== DOCUMENT TYPES =====
export const documentTypesApi = {
  getAll: async (): Promise<DocumentType[]> => {
    const { data } = await api.get('/document-types');
    return data;
  },
  
  getSummary: async (): Promise<{ id: number; name_en: string; name_ar: string; code: string; color?: string }[]> => {
    const { data } = await api.get('/document-types/summary');
    return data;
  },
  
  getById: async (id: number): Promise<DocumentType> => {
    const { data } = await api.get(`/document-types/${id}`);
    return data;
  },
  
  create: async (docType: Partial<DocumentType>): Promise<DocumentType> => {
    const { data } = await api.post('/document-types', docType);
    return data;
  },
  
  update: async (id: number, docType: Partial<DocumentType>): Promise<DocumentType> => {
    const { data } = await api.put(`/document-types/${id}`, docType);
    return data;
  },
  
  delete: async (id: number): Promise<void> => {
    await api.delete(`/document-types/${id}`);
  },
};

// ===== DOCUMENTS =====
export const documentsApi = {
  search: async (filters: SearchFilters & { page?: number; page_size?: number; sort_by?: string; sort_order?: 'asc' | 'desc' }): Promise<PaginatedResponse<DocumentListItem>> => {
    const { data } = await api.post('/documents/search', filters);
    return data;
  },
  
  getById: async (id: number): Promise<Document> => {
    const { data } = await api.get(`/documents/${id}`);
    return data;
  },
  
  create: async (document: Partial<Document>): Promise<Document> => {
    const { data } = await api.post('/documents', document);
    return data;
  },
  
  update: async (id: number, document: Partial<Document>): Promise<Document> => {
    const { data } = await api.put(`/documents/${id}`, document);
    return data;
  },
  
  delete: async (id: number): Promise<void> => {
    await api.delete(`/documents/${id}`);
  },
  
  renew: async (id: number, renewData: { new_dates: { event_key: string; event_date: string }[]; notes?: string }): Promise<Document> => {
    const { data } = await api.post(`/documents/${id}/renew`, renewData);
    return data;
  },
  
  archive: async (id: number): Promise<Document> => {
    const { data } = await api.post(`/documents/${id}/archive`);
    return data;
  },
  
  getHistory: async (id: number): Promise<Document[]> => {
    const { data } = await api.get(`/documents/${id}/history`);
    return data;
  },
  
  uploadAttachment: async (documentId: number, file: File, description?: string, isPrimary?: boolean): Promise<void> => {
    const formData = new FormData();
    formData.append('file', file);
    if (description) formData.append('description', description);
    if (isPrimary) formData.append('is_primary', 'true');
    
    await api.post(`/documents/${documentId}/attachments`, formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    });
  },
  
  deleteAttachment: async (documentId: number, attachmentId: number): Promise<void> => {
    await api.delete(`/documents/${documentId}/attachments/${attachmentId}`);
  },
};

// ===== NOTIFICATIONS =====
export const notificationsApi = {
  getAll: async (params?: { is_read?: boolean; page?: number; page_size?: number }): Promise<PaginatedResponse<Notification> & { unread_count: number }> => {
    const { data } = await api.get('/notifications', { params });
    return data;
  },
  
  markAsRead: async (id: number): Promise<void> => {
    await api.put(`/notifications/${id}/read`);
  },
  
  markAllAsRead: async (): Promise<void> => {
    await api.put('/notifications/read-all');
  },
  
  getUnreadCount: async (): Promise<number> => {
    const { data } = await api.get('/notifications/unread-count');
    return data.count;
  },
};

// ===== AUDIT =====
export const auditApi = {
  getLogs: async (params?: {
    user_id?: number;
    action?: string;
    entity_type?: string;
    entity_id?: number;
    from_date?: string;
    to_date?: string;
    page?: number;
    page_size?: number;
  }): Promise<PaginatedResponse<AuditLog>> => {
    const { data } = await api.get('/audit', { params });
    return data;
  },
  
  getEntityHistory: async (entityType: string, entityId: number): Promise<AuditLog[]> => {
    const { data } = await api.get(`/audit/entity/${entityType}/${entityId}`);
    return data;
  },
};

// ===== SAVED VIEWS =====
export const savedViewsApi = {
  getAll: async (): Promise<SavedView[]> => {
    const { data } = await api.get('/search/views');
    return data;
  },
  
  create: async (view: Partial<SavedView>): Promise<SavedView> => {
    const { data } = await api.post('/search/views', view);
    return data;
  },
  
  update: async (id: number, view: Partial<SavedView>): Promise<SavedView> => {
    const { data } = await api.put(`/search/views/${id}`, view);
    return data;
  },
  
  delete: async (id: number): Promise<void> => {
    await api.delete(`/search/views/${id}`);
  },
  
  setDefault: async (id: number): Promise<void> => {
    await api.put(`/search/views/${id}/default`);
  },
};

// ===== DASHBOARD =====
export const dashboardApi = {
  getOverview: async (): Promise<DashboardResponse> => {
    const { data } = await api.get('/dashboard');
    return data;
  },
  
  getStats: async (): Promise<DashboardResponse['stats']> => {
    const { data } = await api.get('/dashboard/stats');
    return data;
  },
  
  getByType: async (): Promise<DashboardResponse['by_type']> => {
    const { data } = await api.get('/dashboard/by-type');
    return data;
  },
  
  getByOwner: async (): Promise<DashboardResponse['by_owner']> => {
    const { data } = await api.get('/dashboard/by-owner');
    return data;
  },
  
  getUpcomingEvents: async (days?: number): Promise<DashboardResponse['upcoming_events']> => {
    const { data } = await api.get('/dashboard/upcoming', { params: { days } });
    return data;
  },
};

// ===== EXPORT =====
export const exportApi = {
  exportDocuments: async (format: 'xlsx' | 'csv' | 'pdf' = 'xlsx', filters?: SearchFilters): Promise<Blob> => {
    const { data } = await api.post('/search/export', { ...filters, format }, {
      responseType: 'blob',
    });
    return data;
  },
};

// ===== ATTACHMENTS =====
export const attachmentsApi = {
  getByDocument: async (documentId: number): Promise<Attachment[]> => {
    const { data } = await api.get(`/documents/${documentId}/attachments`);
    return data;
  },
  
  upload: async (documentId: number, file: File, description?: string, isPrimary?: boolean): Promise<Attachment> => {
    const formData = new FormData();
    formData.append('file', file);
    if (description) formData.append('description', description);
    if (isPrimary) formData.append('is_primary', 'true');
    
    const { data } = await api.post(`/documents/${documentId}/attachments`, formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    });
    return data;
  },
  
  download: async (attachmentId: number): Promise<Blob> => {
    const { data } = await api.get(`/attachments/${attachmentId}/download`, {
      responseType: 'blob',
    });
    return data;
  },
  
  delete: async (attachmentId: number): Promise<void> => {
    await api.delete(`/attachments/${attachmentId}`);
  },
};

export default api;
