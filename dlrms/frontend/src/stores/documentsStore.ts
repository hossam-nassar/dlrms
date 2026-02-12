// Documents Store using Zustand
import { create } from 'zustand';
import type { DocumentListItem, Document, DocumentType } from '@/types';
import { documentsApi, documentTypesApi } from '@/services/api';

interface Pagination {
  page: number;
  per_page: number;
  total: number;
  pages: number;
}

interface FetchParams {
  search?: string;
  document_type_id?: number;
  status?: string;
  page?: number;
  per_page?: number;
  sort_by?: string;
  sort_order?: 'asc' | 'desc';
}

interface DocumentsState {
  // List state
  documents: DocumentListItem[];
  pagination: Pagination;
  
  // Document types
  documentTypes: DocumentType[];
  
  // Current document
  currentDocument: Document | null;
  
  // Loading states
  loading: boolean;
  loadingDocument: boolean;
  error: string | null;
  
  // Actions
  fetchDocuments: (params?: FetchParams) => Promise<void>;
  fetchDocumentTypes: () => Promise<void>;
  fetchDocument: (id: number) => Promise<void>;
  createDocument: (document: Partial<Document>) => Promise<Document>;
  updateDocument: (id: number, document: Partial<Document>) => Promise<Document>;
  deleteDocument: (id: number) => Promise<void>;
  archiveDocument: (id: number) => Promise<Document>;
  renewDocument: (id: number, data: { new_dates: { event_key: string; event_date: string }[]; notes?: string }) => Promise<Document>;
  clearError: () => void;
  clearCurrentDocument: () => void;
}

export const useDocumentsStore = create<DocumentsState>((set, get) => ({
  documents: [],
  pagination: {
    page: 1,
    per_page: 20,
    total: 0,
    pages: 0,
  },
  documentTypes: [],
  currentDocument: null,
  loading: false,
  loadingDocument: false,
  error: null,
  
  fetchDocuments: async (params?: FetchParams) => {
    set({ loading: true, error: null });
    
    try {
      const response = await documentsApi.search({
        query: params?.search || '',
        document_type_ids: params?.document_type_id ? [params.document_type_id] : [],
        status: params?.status ? [params.status] : [],
        owner_ids: [],
        tags: [],
        is_archived: false,
        page: params?.page || 1,
        page_size: params?.per_page || 20,
        sort_by: params?.sort_by || 'primary_expiry_date',
        sort_order: params?.sort_order || 'asc',
      });
      
      set({
        documents: response.items,
        pagination: {
          page: response.page,
          per_page: response.page_size,
          total: response.total,
          pages: response.total_pages,
        },
        loading: false,
      });
    } catch (error) {
      const message = error instanceof Error ? error.message : 'Failed to fetch documents';
      set({ error: message, loading: false });
    }
  },
  
  fetchDocumentTypes: async () => {
    try {
      const documentTypes = await documentTypesApi.getAll();
      set({ documentTypes });
    } catch (error) {
      console.error('Failed to fetch document types:', error);
    }
  },
  
  fetchDocument: async (id: number) => {
    set({ loadingDocument: true, error: null, currentDocument: null });
    
    try {
      const document = await documentsApi.getById(id);
      set({ currentDocument: document, loadingDocument: false });
    } catch (error) {
      const message = error instanceof Error ? error.message : 'Failed to fetch document';
      set({ error: message, loadingDocument: false });
    }
  },
  
  createDocument: async (document: Partial<Document>) => {
    set({ loading: true, error: null });
    try {
      const created = await documentsApi.create(document);
      set({ loading: false });
      return created;
    } catch (error) {
      const message = error instanceof Error ? error.message : 'Failed to create document';
      set({ error: message, loading: false });
      throw error;
    }
  },
  
  updateDocument: async (id: number, document: Partial<Document>) => {
    set({ loading: true, error: null });
    try {
      const updated = await documentsApi.update(id, document);
      set({ currentDocument: updated, loading: false });
      return updated;
    } catch (error) {
      const message = error instanceof Error ? error.message : 'Failed to update document';
      set({ error: message, loading: false });
      throw error;
    }
  },
  
  deleteDocument: async (id: number) => {
    set({ loading: true, error: null });
    try {
      await documentsApi.delete(id);
      set({ loading: false });
    } catch (error) {
      const message = error instanceof Error ? error.message : 'Failed to delete document';
      set({ error: message, loading: false });
      throw error;
    }
  },
  
  archiveDocument: async (id: number) => {
    set({ loading: true, error: null });
    try {
      const archived = await documentsApi.archive(id);
      set({ loading: false });
      return archived;
    } catch (error) {
      const message = error instanceof Error ? error.message : 'Failed to archive document';
      set({ error: message, loading: false });
      throw error;
    }
  },
  
  renewDocument: async (id: number, data) => {
    set({ loading: true, error: null });
    try {
      const renewed = await documentsApi.renew(id, data);
      set({ currentDocument: renewed, loading: false });
      return renewed;
    } catch (error) {
      const message = error instanceof Error ? error.message : 'Failed to renew document';
      set({ error: message, loading: false });
      throw error;
    }
  },
  
  clearError: () => set({ error: null }),
  clearCurrentDocument: () => set({ currentDocument: null }),
}));
