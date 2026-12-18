export interface User {
  id: number;
  email: string;
  is_active: boolean;
}
export interface TokenResponse {
  access_token: string;
  refresh_token: string;
  token_type: string;
  expires_in: number;
}
export interface Tenant {
  id: number;
  name: string;
  slug: string;
  is_active: boolean;
  created_at: string;
}
export interface TenantMember {
  user_id: number;
  email: string;
  role: "owner" | "admin" | "member" | string;
  created_at: string;
}
export interface Invoice {
  id: number;
  tenant_id: number;
  invoice_number: string;
  customer_name: string;
  amount: string;
  currency: string;
  status: "pending" | "overdue" | "paid" | "cancelled";
  due_date: string | null;
  created_at: string;
  updated_at: string;
}
export interface PaymentApproval {
  id: number;
  tenant_id: number;
  invoice_id: number;
  requested_by: number;
  amount: string;
  currency: string;
  status: string;
  approved_by: number | null;
  approved_at: string | null;
  executed_at: string | null;
  idempotency_key: string;
  created_at: string;
  updated_at: string;
}
export interface DocumentItem {
  id: number;
  original_filename: string;
  content_type: string;
  file_size: number;
  status: string;
  created_at: string;
}
export interface KnowledgeItem {
  id: number;
  title: string;
  content: string;
}
export interface RagSource {
  document_id: number;
  document_name: string;
  chunk_id: number;
  chunk_index: number;
  similarity: number;
}
export interface RagResponse {
  question: string;
  answer: string;
  sources: RagSource[];
}
